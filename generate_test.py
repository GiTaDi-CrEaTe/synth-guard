import argparse

import cv2
import numpy as np


def create_test_video(filename="test_target.mp4", duration_sec=2.0, fps=30.0):
    total_frames = int(duration_sec * fps)
    fourcc = cv2.VideoWriter.fourcc(*'mp4v')
    out = cv2.VideoWriter(filename, fourcc, fps, (640, 480))

    for i in range(total_frames):
        # Generate synthetic checkerboard + noise pattern simulating GAN artifacts
        frame = np.zeros((480, 640, 3), dtype=np.uint8)

        # Simulated facial region with subtle frequency perturbations
        cv2.circle(frame, (320, 240), 120, (180, 200, 220), -1)
        # Add high-frequency periodic grid pattern (GAN checkerboard artifact)
        grid_x, grid_y = np.meshgrid(np.arange(640), np.arange(480))
        checker = ((grid_x // 4 + grid_y // 4) % 2) * 40
        frame[:, :, 0] = np.clip(frame[:, :, 0] + checker, 0, 255)
        frame[:, :, 1] = np.clip(frame[:, :, 1] + checker, 0, 255)
        frame[:, :, 2] = np.clip(frame[:, :, 2] + checker, 0, 255)

        cv2.putText(frame, f"SYNTH_PROBE_FRAME: {i:03d}", (30, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 65), 2)
        out.write(frame)

    out.release()
    print(f"[+] Synthetic test payload '{filename}' generated ({total_frames} frames).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic video test payload for SYNTH-GUARD forensics.")
    parser.add_argument("--filename", default="test_target.mp4", help="Output video file path (.mp4)")
    parser.add_argument("--duration", type=float, default=2.0, help="Duration in seconds")
    parser.add_argument("--fps", type=float, default=30.0, help="Frames per second")
    args = parser.parse_args()

    create_test_video(filename=args.filename, duration_sec=args.duration, fps=args.fps)
