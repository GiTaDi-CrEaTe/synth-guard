import numpy as np
import soundfile as sf
import cv2

def create_suspicious_payload(filename="audio_test.mp4"):
    sr = 22050
    duration = 2.0
    # Generate a pure Sine Wave (mathematically "too perfect" for human speech)
    t = np.linspace(0, duration, int(sr * duration))
    audio_data = np.sin(2 * np.pi * 440 * t) # Pure 440Hz tone

    # Save a dummy video with this "robotic" audio
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(filename, fourcc, 30.0, (640, 480))
    for _ in range(60):
        out.write(np.zeros((480, 640, 3), dtype=np.uint8))
    out.release()
    
    # In a real app, we'd mux these, but for this test, we just save the wav separately 
    # to mimic what VideoDemolisher extracts.
    sf.write("data/processed/temp_audio.wav", audio_data, sr)
    print("[+] Robotic payload generated. Testing spectral flatness...")

if __name__ == "__main__":
    create_suspicious_payload()