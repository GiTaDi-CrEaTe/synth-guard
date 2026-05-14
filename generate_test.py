import cv2
import numpy as np

def create_test_video(filename="test_target.mp4"):
    # Create a 2-second video, 30fps, 640x480
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(filename, fourcc, 30.0, (640, 480))

    for i in range(60):
        # Generate random "noise" that looks like a flickering screen
        frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        # Add some text so it's not just static
        cv2.putText(frame, f"PROBE_FRAME: {i}", (50, 50), 
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        out.write(frame)
    
    out.release()
    print(f"[+] Synthetic test video '{filename}' generated.")

if __name__ == "__main__":
    create_test_video()