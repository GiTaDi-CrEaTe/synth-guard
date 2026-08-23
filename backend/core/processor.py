import hashlib
import os
import subprocess
import time
import uuid
from typing import Any

import cv2
import imageio_ffmpeg
import numpy as np

from .forensics import ForensicEngine


class MediaForensicProcessor:
    """
    Multi-Modal Media Forensic Pipeline.
    Orchestrates spatial frequency, biological pulse, acoustic vocoder,
    temporal continuity, and container metadata forensic assessments.
    Features robust ambient noise rejection and non-face bypass to eliminate false positives.
    """

    def __init__(self, upload_path: str, output_dir: str) -> None:
        self.upload_path = upload_path
        self.output_dir = output_dir
        self.engine = ForensicEngine()

    def _compute_file_hash(self) -> str:
        """Computes SHA-256 hash of the media file for audit provenance."""
        sha256 = hashlib.sha256()
        try:
            with open(self.upload_path, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    sha256.update(chunk)
            return sha256.hexdigest()
        except OSError:
            return "unknown"

    def _extract_audio(self, target_wav_path: str) -> bool:
        """
        Extracts audio track from the media container using bundled FFmpeg.
        Returns True if audio track was extracted successfully, False otherwise.
        """
        try:
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            cmd = [
                ffmpeg_exe,
                "-y",
                "-i", self.upload_path,
                "-vn",
                "-acodec", "pcm_s16le",
                "-ar", "22050",
                "-ac", "1",
                target_wav_path
            ]
            result = subprocess.run(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False
            )
            return bool(
                result.returncode == 0
                and os.path.exists(target_wav_path)
                and os.path.getsize(target_wav_path) > 0
            )
        except (OSError, subprocess.SubprocessError, Exception):
            return False

    def run_full_audit(self) -> dict[str, Any]:
        start_time = time.perf_counter()
        os.makedirs(self.output_dir, exist_ok=True)

        if not os.path.exists(self.upload_path):
            raise FileNotFoundError(f"Media file '{self.upload_path}' does not exist.")

        file_size_bytes = os.path.getsize(self.upload_path)
        if file_size_bytes == 0:
            raise ValueError("Uploaded media file is empty (0 bytes).")

        file_hash = self._compute_file_hash()

        # 1. Ingest Video Frames with OpenCV
        cap = cv2.VideoCapture(self.upload_path)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        total_frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        duration_sec = total_frame_count / fps if fps > 0 and total_frame_count > 0 else 0.0

        frames: list[np.ndarray] = []
        try:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret or len(frames) >= 120:  # Sample up to 120 frames
                    break
                frames.append(frame)
        finally:
            cap.release()

        # Fallback: if OpenCV failed to decode video frames (e.g. YouTube AV1 / VP9 / WebM stream),
        # use imageio_ffmpeg to decode frames directly.
        if len(frames) == 0:
            try:
                reader = imageio_ffmpeg.read_frames(self.upload_path)
                meta = next(reader)
                if width == 0 or height == 0:
                    width, height = meta.get('size', (0, 0))
                if fps <= 0:
                    fps = float(meta.get('fps', 30.0))
                if duration_sec <= 0:
                    duration_sec = float(meta.get('duration', 0.0))

                w_meta, h_meta = meta.get('size', (0, 0))
                if w_meta > 0 and h_meta > 0:
                    for raw_frame in reader:
                        if len(frames) >= 120:
                            break
                        rgb_frame = np.frombuffer(raw_frame, dtype=np.uint8).reshape((h_meta, w_meta, 3))
                        bgr_frame = rgb_frame[:, :, ::-1].copy()
                        frames.append(bgr_frame)
                reader.close()
            except Exception:
                pass

        if fps <= 0:
            fps = 30.0

        # 2. Extract and Process Audio with unique temporary filename
        audio_token = uuid.uuid4().hex[:12]
        audio_path = os.path.join(self.output_dir, f"tmp_{audio_token}_audio.wav")
        has_audio = False

        try:
            has_audio = self._extract_audio(audio_path)

            if len(frames) == 0 and not has_audio:
                raise ValueError("Could not decode video or audio frames from media file. Ensure the media codec is valid.")

            # 3. Execute Forensic Modalities with Context Verification
            pulse_score, face_detected, pulse_diagnostic = (
                self.engine.analyze_pulse(frames, fps=fps) if frames else (0.10, False, "No frames")
            )
            structural_score = self.engine.analyze_frequency_dct(frames) if frames else 0.10
            audio_score, is_vocal_speech, audio_diagnostic = (
                self.engine.analyze_audio_spectral(audio_path) if has_audio else (0.10, False, "No audio stream")
            )
            temporal_score = self.engine.analyze_temporal_coherence(frames) if frames else 0.10
            metadata_score = self.engine.analyze_metadata(self.upload_path)

            # 4. Non-Linear Forensic Evidence Fusion (Power-Mean L2 Fusion)
            # Modality weights: Biological 25% | Structural 25% | Spectral 20% | Temporal 15% | Metadata 15%
            weights = np.array([0.25, 0.25, 0.20, 0.15, 0.15])
            scores = np.array([pulse_score, structural_score, audio_score, temporal_score, metadata_score])

            l2_weighted = float(np.sqrt(np.sum(weights * (scores ** 2))))
            linear_weighted = float(np.sum(weights * scores))

            max_primary = max(pulse_score, structural_score, audio_score)
            flagged_modalities = sum(1 for s in scores if s >= 0.55)
            high_modalities = sum(1 for s in scores if s >= 0.70)

            # Composite weighted fusion
            composite_score = 0.60 * l2_weighted + 0.40 * linear_weighted

            # Evidentiary Disjunction: Boost if multiple affirmative anomaly indicators are detected
            if flagged_modalities >= 2:
                composite_score = max(composite_score, 0.45 + (0.08 * flagged_modalities))
            elif max_primary >= 0.70:
                composite_score = max(composite_score, 0.42)
            elif max_primary >= 0.60:
                composite_score = max(composite_score, 0.36)

            total_risk = float(np.clip(composite_score, 0.05, 0.95))

            # Classification Verdict Determination
            if total_risk >= 0.58 or high_modalities >= 2 or (flagged_modalities >= 2 and max_primary >= 0.70):
                verdict = "CRITICAL"
            elif total_risk >= 0.35 or flagged_modalities >= 1 or max_primary >= 0.60:
                verdict = "SUSPICIOUS"
            else:
                verdict = "SAFE"

            frame_conf = (len(frames) / 120.0) * 15.0 if len(frames) > 0 else 0.0
            confidence = float(np.clip(80.0 + frame_conf + (5.0 if has_audio else 0.0), 75.0, 99.0))

            # 5. Build Structured Forensic Findings
            findings: list[dict[str, str]] = []
            if face_detected and pulse_score >= 0.50:
                findings.append({
                    "severity": "HIGH" if pulse_score >= 0.70 else "MEDIUM",
                    "category": "Biological Coherence",
                    "message": "Disrupted cardiac pulse periodicity detected. Facial skin region lacks physiological blood perfusion modulation."
                })
            if structural_score >= 0.50:
                findings.append({
                    "severity": "HIGH" if structural_score >= 0.70 else "MEDIUM",
                    "category": "Spatial Frequency",
                    "message": "Elevated 2D-DCT high-frequency energy detected. Residuals match neural upsampling (transposed convolution) signatures."
                })
            if is_vocal_speech and audio_score >= 0.50:
                findings.append({
                    "severity": "HIGH" if audio_score >= 0.70 else "MEDIUM",
                    "category": "Acoustic Spectrum",
                    "message": "Synthetic vocoder phase flatness or compressed acoustic dynamic variance detected."
                })
            if temporal_score >= 0.50:
                findings.append({
                    "severity": "HIGH" if temporal_score >= 0.70 else "MEDIUM",
                    "category": "Temporal Continuity",
                    "message": "Inter-frame boundary dissimilarity and edge flickering detected across sequential frames."
                })
            if metadata_score >= 0.50:
                findings.append({
                    "severity": "MEDIUM",
                    "category": "Container Metadata",
                    "message": "Container metadata contains known synthetic generation or manipulation tool signatures."
                })

            if not findings:
                findings.append({
                    "severity": "LOW",
                    "category": "Baseline Verification",
                    "message": "All biological, frequency, and acoustic signatures are within natural authentic thresholds."
                })

            execution_latency_ms = round((time.perf_counter() - start_time) * 1000, 1)

            return {
                "biological_risk": round(float(pulse_score), 2),
                "structural_risk": round(float(structural_score), 2),
                "spectral_risk": round(float(audio_score), 2),
                "temporal_risk": round(float(temporal_score), 2),
                "metadata_risk": round(float(metadata_score), 2),
                "combined_score": round(float(total_risk), 2),
                "verdict": verdict,
                "confidence_percentage": round(confidence, 1),
                "has_audio": has_audio,
                "frames_analyzed": len(frames),
                "media_properties": {
                    "resolution": f"{width}x{height}" if width and height else "Standard",
                    "fps": round(fps, 1),
                    "duration_seconds": round(duration_sec, 2),
                    "file_size_mb": round(file_size_bytes / (1024 * 1024), 2),
                    "sha256": file_hash[:16] + "..." if len(file_hash) > 16 else file_hash,
                    "facial_track_status": "Verified Facial ROI" if face_detected else "No Frontal Face Tracked",
                    "acoustic_track_status": "Vocal Speech Track" if is_vocal_speech else "Ambient / Mechanical Track"
                },
                "diagnostics": [f["message"] for f in findings],
                "findings": findings,
                "execution_latency_ms": execution_latency_ms
            }
        finally:
            # Clean up temporary audio file unconditionally
            if os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                except OSError:
                    pass


# Backwards compatibility alias
VideoDemolisher = MediaForensicProcessor
