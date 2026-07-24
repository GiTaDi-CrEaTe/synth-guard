import os

import cv2

from .forensics import ForensicEngine


class VideoDemolisher:
    def __init__(self, upload_path, output_dir):
        self.upload_path = upload_path
        self.output_dir = output_dir
        self.engine = ForensicEngine()

    def run_full_audit(self):
        cap = cv2.VideoCapture(self.upload_path)
        frames = []
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret or len(frames) > 100: # Limit to 100 frames for speed
                break
            frames.append(frame)
        cap.release()

        pulse_score = self.engine.analyze_pulse(frames)
        structural_score = self.engine.analyze_frequency_dct(frames)
        audio_path = os.path.join(self.output_dir, "raw_audio.wav")
        audio_score = self.engine.analyze_audio_spectral(audio_score)
        metadata_score = self.engine.analyze_metadata(self.upload_path)
        
        # 2. Weighted Matrix (The 2026 Standard)
        # Structural: 30% | Biological: 25% | Spectral: 25% | Metadata: 20%
        total_risk = (structural_score * 0.3) + (pulse_score * 0.25) + \
                     (audio_score * 0.25) + (metadata_score * 0.2)
        
        return {
            "biological_risk": round(pulse_score, 2),
            "structural_risk": round(structural_score, 2),
            "spectral_risk": round(audio_score, 2),
            "metadata_risk": round(metadata_score, 2),
            "combined_score": round(total_risk, 2),
            "verdict": "CRITICAL" if total_risk > 0.7 else "SUSPICIOUS" if total_risk > 0.4 else "SAFE"
        }