import cv2
import numpy as np

cap = cv2.VideoCapture("final.mp4")
frames = []
while True:
    ok, im = cap.read()
    if not ok:
        break
    frames.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32))
frames = np.array(frames)

d_adj  = np.mean([np.mean((frames[i] - frames[i-1]) ** 2)
                  for i in range(1, len(frames))])
d_seam = np.mean((frames[-1] - frames[0]) ** 2)

print(f"adjacent MSE {d_adj:.3f} | seam MSE {d_seam:.3f} | ratio {d_seam / d_adj:.3f}")

assert d_seam < d_adj, "SEAM FAILS — fix before rendering finals"
print("SEAM OK — ratio under 1.0")
