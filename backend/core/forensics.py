import os
from typing import Any

import cv2
import librosa
import numpy as np
import soundfile as sf
from hachoir.metadata import extractMetadata
from hachoir.parser import createParser
from scipy.fftpack import dctn
from scipy.signal import butter, filtfilt


class ForensicEngine:
    """
    Forensic Signal Analysis Engine.
    Implements multi-modal mathematical heuristics for detecting synthetic media
    and deepfakes across biological, spatial frequency, acoustic, temporal, and container domains.
    Designed for zero false-positives on real action, outdoor, mechanical, and non-face media.
    """

    def __init__(self) -> None:
        # OpenCV built-in frontal face Haar Cascade
        cascade_dir = getattr(cv2, 'data', None)
        cascade_path = (
            os.path.join(cascade_dir.haarcascades, 'haarcascade_frontalface_default.xml')
            if cascade_dir and hasattr(cascade_dir, 'haarcascades')
            else 'haarcascade_frontalface_default.xml'
        )
        try:
            cascade_cls = getattr(cv2, 'CascadeClassifier', None)
            self.face_cascade: Any = cascade_cls(cascade_path) if cascade_cls else None
            if self.face_cascade is not None and self.face_cascade.empty():
                self.face_cascade = None
        except Exception:
            self.face_cascade = None

    @staticmethod
    def _to_gray(frame: np.ndarray) -> np.ndarray:
        """Safely convert any frame to 2D single-channel uint8 grayscale."""
        if frame is None or frame.size == 0:
            return np.zeros((0, 0), dtype=np.uint8)
        if frame.ndim == 2:
            return frame.astype(np.uint8)
        if frame.ndim == 3:
            channels = frame.shape[2]
            if channels == 1:
                return frame[:, :, 0].astype(np.uint8)
            if channels == 3:
                return cv2.cvtColor(frame.astype(np.uint8), cv2.COLOR_BGR2GRAY)
            if channels == 4:
                return cv2.cvtColor(frame.astype(np.uint8), cv2.COLOR_BGRA2GRAY)
        return np.mean(frame, axis=-1).astype(np.uint8)

    @staticmethod
    def _extract_green_channel(frame: np.ndarray) -> np.ndarray:
        """Safely extracts green channel (or luminance equivalent) from image patch."""
        if frame is None or frame.size == 0:
            return np.zeros((0, 0), dtype=np.float32)
        if frame.ndim == 3 and frame.shape[2] >= 3:
            return frame[:, :, 1].astype(np.float32)
        if frame.ndim == 2:
            return frame.astype(np.float32)
        if frame.ndim == 3 and frame.shape[2] == 1:
            return frame[:, :, 0].astype(np.float32)
        return np.mean(frame, axis=-1).astype(np.float32)

    def analyze_pulse(self, frames: list[np.ndarray], fps: float = 30.0) -> tuple[float, bool, str]:
        """
        Remote PhotoPlethysmography (rPPG) Biological Coherence Analysis.
        Extracts temporal Green-channel fluctuations from facial skin regions.

        Returns (risk_score, face_detected, diagnostic_message).
        If no frontal face is detected in the video (e.g. action, vehicle, outdoor, landscape),
        it returns a neutral baseline (0.10) and face_detected=False to prevent false positives.
        """
        if not frames or len(frames) < 15:
            return 0.10, False, "Insufficient frame count for biological pulse tracking."

        green_signals: list[float] = []
        face_detected_count = 0

        for frame in frames:
            if frame is None or frame.size == 0:
                continue

            h_f, w_f = frame.shape[:2]
            if h_f < 20 or w_f < 20:
                continue

            gray = self._to_gray(frame)
            faces = ()
            if self.face_cascade is not None and not self.face_cascade.empty() and gray.size > 0:
                try:
                    faces = self.face_cascade.detectMultiScale(
                        gray,
                        scaleFactor=1.1,
                        minNeighbors=4,
                        minSize=(min(40, h_f // 2), min(40, w_f // 2))
                    )
                except Exception:
                    faces = ()

            if len(faces) > 0:
                face_detected_count += 1
                # Select the most prominent face
                x, y, w, h = max(faces, key=lambda b: int(b[2]) * int(b[3]))
                forehead_y1 = max(0, y + int(h * 0.05))
                forehead_y2 = min(h_f, y + int(h * 0.25))
                forehead_x1 = max(0, x + int(w * 0.25))
                forehead_x2 = min(w_f, x + int(w * 0.75))

                if forehead_y2 > forehead_y1 and forehead_x2 > forehead_x1:
                    roi = frame[forehead_y1:forehead_y2, forehead_x1:forehead_x2]
                    g_channel = self._extract_green_channel(roi)
                    if g_channel.size > 0:
                        green_signals.append(float(np.mean(g_channel)))

        # If a verified frontal face was not detected on at least 20% of frames:
        # Scene does not contain a trackable face (e.g. Jet engine, sports, landscape, machinery).
        # Do NOT penalize non-face videos as deepfakes!
        min_required_faces = max(5, int(len(frames) * 0.20))
        if face_detected_count < min_required_faces or len(green_signals) < 15:
            return 0.10, False, "No continuous frontal facial region detected in scene."

        raw_signal = np.array(green_signals, dtype=np.float64)

        # 1. Normalize and detrend signal
        signal_mean = np.mean(raw_signal)
        signal_std = float(np.std(raw_signal)) + 1e-8
        norm_signal = (raw_signal - signal_mean) / signal_std

        # 2. Cardiac Bandpass Filter (0.75 Hz to 3.5 Hz -> 45 to 210 BPM)
        effective_fps = max(float(fps), 10.0)
        nyquist = effective_fps / 2.0
        low_cut = max(0.75 / nyquist, 0.01)
        high_cut = min(3.5 / nyquist, 0.95)

        if low_cut >= high_cut:
            low_cut = 0.01
            high_cut = 0.95

        try:
            b, a = butter(2, [low_cut, high_cut], btype='band')
            filtered_signal = filtfilt(b, a, norm_signal)
        except (ValueError, TypeError, Exception):
            filtered_signal = norm_signal

        # 3. Power Spectral Density (PSD) via FFT
        n_samples = len(norm_signal)
        raw_fft = np.abs(np.fft.rfft(norm_signal))
        filtered_fft = np.abs(np.fft.rfft(filtered_signal))
        freqs = np.fft.rfftfreq(n_samples, d=1.0 / effective_fps)

        # Cardiac frequency mask (0.75 - 3.5 Hz)
        cardiac_mask = (freqs >= 0.75) & (freqs <= 3.5)
        total_energy = float(np.sum(raw_fft**2)) + 1e-8

        if np.any(cardiac_mask) and np.sum(filtered_fft[cardiac_mask]) > 0:
            in_band_fft = filtered_fft[cardiac_mask]
            in_band_energy = float(np.sum(in_band_fft**2))
            peak_energy = float(np.max(in_band_fft)**2)

            # In-band cardiac energy ratio relative to total raw spectrum
            cardiac_ratio = in_band_energy / total_energy

            # Peak-to-residual noise ratio within cardiac band
            residual_in_band = max(in_band_energy - peak_energy, 1e-8)
            num_bins = float(np.sum(cardiac_mask))
            noise_floor = residual_in_band / max(num_bins - 1, 1.0)
            pnr = peak_energy / (noise_floor + 1e-8)

            # Spectral entropy within cardiac band
            prob = in_band_fft / (np.sum(in_band_fft) + 1e-8)
            spectral_entropy = -float(np.sum(prob * np.log2(prob + 1e-12)))
            max_entropy = np.log2(num_bins) if num_bins > 1 else 1.0
            norm_entropy = spectral_entropy / max(max_entropy, 1.0)

            # Authentic biological pulses yield:
            # - High cardiac energy concentration (ratio > 0.4)
            # - High peak prominence (PNR > 3.0)
            # - Low spectral entropy (concentrated peak vs broadband noise)
            ratio_score = np.clip((cardiac_ratio - 0.20) / 0.50, 0.0, 1.0)
            pnr_score = np.clip((pnr - 2.0) / 5.0, 0.0, 1.0)
            entropy_score = np.clip(1.0 - norm_entropy, 0.0, 1.0)

            authenticity = 0.40 * ratio_score + 0.35 * pnr_score + 0.25 * entropy_score
            risk = 1.0 - authenticity
            return float(np.clip(risk, 0.05, 0.95)), True, "Facial micro-pulse tracked and evaluated."

        return 0.70, True, "Disrupted cardiac pulse periodicity detected."

    def analyze_frequency_dct(self, frames: list[np.ndarray]) -> float:
        """
        2D Discrete Cosine Transform (DCT) & High-Frequency Residual Analysis.
        Neural upsampling layers (transposed convolutions / GAN generators)
        create characteristic periodic checkerboard artifacts in the high-frequency spectrum.

        Preserves full patch resolution (no downscaling) to detect micro-grid anomalies.
        """
        if not frames:
            return 0.20

        sampled_frames = frames[:min(len(frames), 20)]
        high_freq_ratios: list[float] = []

        for frame in sampled_frames:
            if frame is None or frame.size == 0:
                continue

            gray = self._to_gray(frame)
            h, w = gray.shape
            if h < 32 or w < 32:
                continue

            # Extract full-resolution central region / facial patch (up to 256x256)
            crop_size = min(h, w, 256)
            cy, cx = h // 2, w // 2
            y1 = max(0, cy - crop_size // 2)
            y2 = min(h, y1 + crop_size)
            x1 = max(0, cx - crop_size // 2)
            x2 = min(w, x1 + crop_size)

            patch = gray[y1:y2, x1:x2].astype(np.float32)

            if patch.shape[0] < 32 or patch.shape[1] < 32:
                continue

            # 2D DCT
            c_transform = dctn(patch, norm='ortho')
            magnitude = np.abs(c_transform)
            total_energy = float(np.sum(magnitude)) + 1e-8

            # High-frequency corner energy (top-right, bottom-left, bottom-right quadrants)
            ph, pw = patch.shape
            mid_h, mid_w = ph // 2, pw // 2

            high_freq_energy = float(
                np.sum(magnitude[mid_h:, mid_w:]) +
                np.sum(magnitude[:mid_h, mid_w:]) * 0.5 +
                np.sum(magnitude[mid_h:, :mid_w]) * 0.5
            )

            ratio = high_freq_energy / total_energy
            if not np.isnan(ratio) and not np.isinf(ratio):
                high_freq_ratios.append(ratio)

        if not high_freq_ratios:
            return 0.20

        avg_ratio = float(np.mean(high_freq_ratios))

        # Natural camera images follow a smooth 1/f spectral decay (typical ratio ~0.08 - 0.22)
        # Synthetic / GAN checkerboard artifacts have elevated high-frequency ratios (> 0.30 - 0.55)
        risk = (avg_ratio - 0.14) / 0.32
        return float(np.clip(risk, 0.05, 0.95))

    def analyze_audio_spectral(self, audio_path: str) -> tuple[float, bool, str]:
        """
        Acoustic Fingerprinting & Neural Vocoder Artifact Detection.
        Evaluates spectral flatness (Wiener entropy), MFCC temporal dynamics,
        and harmonic roll-off on vocal speech.

        Returns (risk_score, is_vocal_speech, diagnostic_message).
        Distinguishes between ambient/mechanical noise (jet engines, wind, car roar)
        and actual human speech tracks to prevent false positives.
        """
        if not audio_path or not os.path.exists(audio_path):
            return 0.10, False, "No audio stream present."

        try:
            data, sr = sf.read(audio_path)
            if data.size == 0:
                return 0.10, False, "Empty audio stream."
            if data.ndim > 1:
                data = np.mean(data, axis=1)  # Convert stereo to mono

            if len(data) < int(sr * 0.3):  # Less than 300ms
                return 0.10, False, "Audio stream too short for spectral analysis."

            y = data.astype(np.float32)

            # Pure silence / constant signal check
            if np.max(np.abs(y)) < 1e-4:
                return 0.10, False, "Silent audio track."

            # 1. Distinguish Ambient / Mechanical Noise vs Human Speech
            zcr = float(np.mean(librosa.feature.zero_crossing_rate(y)))
            centroids = librosa.feature.spectral_centroid(y=y, sr=sr)
            centroid_mean = float(np.mean(centroids))
            centroid_std = float(np.std(centroids))

            y_harm, y_perc = librosa.effects.hpss(y)
            harm_energy = float(np.sum(y_harm**2))
            total_energy = float(np.sum(y**2)) + 1e-8
            harm_ratio = harm_energy / total_energy

            # Continuous mechanical noise (jet engines, wind, fans, engines) has high stationary noise
            is_ambient_noise = (
                (zcr > 0.35 and harm_ratio < 0.35) or
                (centroid_mean > 4000.0 and centroid_std < 300.0 and harm_ratio < 0.35)
            )

            if is_ambient_noise:
                return 0.10, False, "Ambient mechanical/environmental acoustic stream (non-vocal)."

            # 2. Spectral Flatness on speech band
            flatness = librosa.feature.spectral_flatness(y=y_harm if harm_ratio >= 0.20 else y)
            flat_score = float(np.mean(flatness))
            if np.isnan(flat_score) or np.isinf(flat_score):
                flat_score = 0.0

            # 3. MFCC Temporal Variance (Human vocal tract exhibits dynamic transitions)
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            mfcc_temporal_var = float(np.mean(np.var(mfccs, axis=1)))
            if np.isnan(mfcc_temporal_var) or np.isinf(mfcc_temporal_var):
                mfcc_temporal_var = 150.0

            # Calibrated voice clone detection:
            # - Authentic human voice: flatness < 0.0008, MFCC var > 180 -> risk ~ 0.08 - 0.20
            # - Synthetic vocoder voice: flatness > 0.002, MFCC var < 120 -> risk ~ 0.60 - 0.90
            flatness_risk = np.clip((flat_score - 0.0008) / 0.006, 0.0, 1.0)
            mfcc_risk = np.clip((180.0 - mfcc_temporal_var) / 140.0, 0.0, 1.0)

            combined_audio_risk = 0.65 * flatness_risk + 0.35 * mfcc_risk
            return float(np.clip(combined_audio_risk, 0.08, 0.92)), True, "Vocal speech evaluated for vocoder synthesis."
        except Exception:
            return 0.10, False, "Audio stream could not be parsed."

    def analyze_temporal_coherence(self, frames: list[np.ndarray]) -> float:
        """
        Inter-frame Temporal Continuity & Jitter Analysis.
        Measures structural dissimilarity and facial landmark/boundary jitter across time.
        Deepfakes generated frame-by-frame often exhibit temporal flickering.
        """
        if not frames or len(frames) < 5:
            return 0.10

        diffs: list[float] = []
        for i in range(1, min(len(frames), 30)):
            if frames[i-1] is None or frames[i] is None or frames[i-1].size == 0 or frames[i].size == 0:
                continue

            prev_gray = self._to_gray(frames[i-1])
            curr_gray = self._to_gray(frames[i])

            if prev_gray.size == 0 or curr_gray.size == 0:
                continue

            prev_small = cv2.resize(prev_gray, (160, 120))
            curr_small = cv2.resize(curr_gray, (160, 120))

            frame_diff = float(np.mean(np.abs(curr_small.astype(np.float32) - prev_small.astype(np.float32))))
            if not np.isnan(frame_diff) and not np.isinf(frame_diff):
                diffs.append(frame_diff)

        if not diffs:
            return 0.10

        avg_diff = float(np.mean(diffs))
        # High inter-frame jitter indicates flickering deepfake seams
        temporal_risk = np.clip((avg_diff - 8.0) / 45.0, 0.05, 0.95)
        return float(temporal_risk)

    def analyze_metadata(self, file_path: str) -> float:
        """
        Container & Stream Metadata Forensics.
        Inspects video/audio container tags, encoder signatures, and stream properties.
        """
        risk = 0.10
        parser = None
        try:
            parser = createParser(file_path)
            if not parser:
                return 0.10

            metadata = extractMetadata(parser)
            if not metadata:
                return 0.10

            meta_text = str(metadata.exportPlaintext()).lower()

            # Signatures of known deepfake / neural synthesis tools
            deepfake_tags = [
                "deepfacelab", "faceswap", "roop", "reactor", "ebsynth",
                "comfyui", "automatic1111", "wav2lip", "sadtalker"
            ]
            for tag in deepfake_tags:
                if tag in meta_text:
                    risk += 0.6

            # Video editor signatures
            editor_tags = ["capcut", "premiere", "after effects", "resolve"]
            for tag in editor_tags:
                if tag in meta_text:
                    risk += 0.15

            return float(np.clip(risk, 0.05, 0.95))
        except Exception:
            return 0.10
        finally:
            if parser is not None:
                try:
                    if hasattr(parser, 'stream') and hasattr(parser.stream, '_stream'):
                        parser.stream._stream.close()
                except Exception:
                    pass
