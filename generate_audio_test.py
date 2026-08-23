import argparse
import os
import subprocess
import tempfile

import cv2
import imageio_ffmpeg
import numpy as np
import soundfile as sf


def create_suspicious_payload(filename="audio_test.mp4", duration=2.0, sr=22050):
    with tempfile.TemporaryDirectory() as tmp_dir:
        temp_raw_video = os.path.join(tmp_dir, "_temp_video_track.mp4")
        temp_raw_audio = os.path.join(tmp_dir, "_temp_audio_track.wav")

        # 1. Generate Synthetic Pure Tone / Vocoder Simulation
        t = np.linspace(0, duration, int(sr * duration))
        # Combine unnatural static harmonics (pure 440Hz + 880Hz + high frequency phase noise)
        audio_data = (0.5 * np.sin(2 * np.pi * 440 * t) +
                      0.3 * np.sin(2 * np.pi * 880 * t) +
                      0.1 * np.random.normal(0, 0.05, len(t)))
        sf.write(temp_raw_audio, audio_data.astype(np.float32), sr)

        # 2. Generate video frames
        total_frames = int(duration * 30.0)
        fourcc = cv2.VideoWriter.fourcc(*'mp4v')
        out = cv2.VideoWriter(temp_raw_video, fourcc, 30.0, (640, 480))
        for i in range(total_frames):
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, f"SYNTH_AUDIO_PAYLOAD: {i:03d}", (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 65), 2)
            cv2.circle(frame, (320, 240), 80, (0, 120, 255), -1)
            out.write(frame)
        out.release()

        # 3. Mux audio and video using bundled ffmpeg
        try:
            ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            cmd = [
                ffmpeg_exe, "-y",
                "-i", temp_raw_video,
                "-i", temp_raw_audio,
                "-c:v", "copy",
                "-c:a", "aac",
                filename
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            print(f"[+] Multi-modal synthetic audio payload '{filename}' created.")
        except Exception as e:
            if os.path.exists(temp_raw_video):
                os.replace(temp_raw_video, filename)
            print(f"[!] Audio muxing warning: {e}. Output saved as '{filename}'.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic audio/video payload for SYNTH-GUARD forensics.")
    parser.add_argument("--filename", default="audio_test.mp4", help="Output video file path (.mp4)")
    parser.add_argument("--duration", type=float, default=2.0, help="Duration in seconds")
    parser.add_argument("--sr", type=int, default=22050, help="Audio sample rate")
    args = parser.parse_args()

    create_suspicious_payload(filename=args.filename, duration=args.duration, sr=args.sr)
