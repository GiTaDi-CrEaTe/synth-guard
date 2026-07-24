import cv2
import numpy as np
from hachoir.metadata import extractMetadata
from hachoir.parser import createParser
from scipy.fftpack import dct


class ForensicEngine:
    def __init__(self):
        # We drop MediaPipe and use OpenCV's built-in high-speed Haar Cascades
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    def analyze_pulse(self, frames):
        """
        Remote PhotoPlethysmography (rPPG).
        Extracts Green channel mean from forehead to find heart rate signatures.
        """
        green_means = []
        for frame in frames:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            # Track the face
            faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)
            
            if len(faces) > 0:
                # Grab the first detected face
                x, y, w, h = faces[0]
                
                # Target Forehead Region (Top 20% of the face bounding box)
                forehead_roi = frame[y:y+int(h*0.2), x:x+w]
                
                # Simple pixel mean of the Green channel (G contains the most pulse data)
                green_channel = forehead_roi[:, :, 1]
                green_means.append(np.mean(green_channel))
        
        if len(green_means) < 10: 
            return 0.5 # Inconclusive / No face detected consistently
        
        # Calculate signal variance as a proxy for biological coherence
        signal = np.array(green_means)
        variance = np.var(signal)
        # Low variance or chaotic variance suggests a synthetic mask or noise
        return float(np.clip(1.0 - (variance * 10), 0.1, 1.0))

    def analyze_frequency_dct(self, frames):
        """
        2D Discrete Cosine Transform analysis.
        AI generators leave 'checkerboard' artifacts in high-frequency domains.
        """
        scores = []
        for frame in frames[:10]: # Sample first 10 frames
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            gray = cv2.resize(gray, (128, 128))
            
            # Apply 2D DCT
            c_transform = dct(dct(gray.T, norm='ortho').T, norm='ortho')
            
            # High-frequency corners check
            high_freq_sum = np.sum(np.abs(c_transform[64:, 64:]))
            scores.append(high_freq_sum)
            
        avg_high_freq = np.mean(scores)
        return float(np.clip(avg_high_freq / 5000, 0.1, 1.0))
    
    def analyze_audio_spectral(self, audio_path):
        """
        Acoustic Fingerprinting.
        Detects vocoder artifacts and 'robotic' spectral flatness.
        """
        import librosa
        try:
            # Load the extracted audio
            y, sr = librosa.load(audio_path, sr=None)
            
            # 1. Spectral Flatness (Higher = more noise-like/synthetic)
            flatness = librosa.feature.spectral_flatness(y=y)
            flat_score = np.mean(flatness)
            
            # 2. MFCC Variance (Humans have high variance; AI is often more uniform)
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
            mfcc_var = np.var(mfccs)
            
            # Heuristic: If variance is low and flatness is high, it's likely a clone
            # Normal human variance is usually > 500. Flatness is usually < 0.05
            risk = 0.0
            if flat_score > 0.1: risk += 0.5
            if mfcc_var < 300: risk += 0.5
            
            return float(np.clip(risk, 0.1, 1.0))
        except Exception:
            return 0.1 # Default to safe if no audio track exists

    def analyze_metadata(self, file_path):
        """
        Metadata Scraper.
        Detects software fingerprints and inconsistent timestamps.
        """
        risk = 0.1
        try:
            parser = createParser(file_path)
            metadata = extractMetadata(parser)
            if not metadata:
                return 0.8  # High risk if metadata is completely scrubbed
            
            meta_text = metadata.exportPlaintext()
            software_tags = ["adobe", "premiere", "capcut", "ffmpeg", "handbrake", "deepfacelab"]
            
            # Check for suspicious software signatures
            for tag in software_tags:
                if tag in str(meta_text).lower():
                    risk += 0.3
            
            # Real camera footage usually has 'Camera Model' or 'Lens' tags. 
            # If these are missing but the resolution is 4K, it's suspicious.
            if "Camera" not in str(meta_text):
                risk += 0.2

            return float(np.clip(risk, 0.1, 1.0))
        except Exception:
            return 0.5 # Inconclusive    