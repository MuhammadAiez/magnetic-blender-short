import cv2
import numpy as np

cap = cv2.VideoCapture("render_nograin.mp4")
out = cv2.VideoWriter("moshed.mp4",
                      cv2.VideoWriter_fourcc(*"mp4v"),
                      30, (1920, 1080))

# Only bleed on the dive and the drop cuts. Everywhere else: clean.
GLITCH = set(range(300, 340)) | set(range(455, 475))

prev_src = prev_out = None

for i in range(624):
    ok, src = cap.read()
    if not ok:
        break

    if i in GLITCH and prev_src is not None:
        flow = cv2.calcOpticalFlowFarneback(
            cv2.cvtColor(prev_src, cv2.COLOR_BGR2GRAY),
            cv2.cvtColor(src, cv2.COLOR_BGR2GRAY),
            None, 0.5, 4, 25, 4, 7, 1.5, 0)

        h, w = flow.shape[:2]
        gx, gy = np.meshgrid(np.arange(w), np.arange(h))

        warped = cv2.remap(
            prev_out,
            (gx + flow[..., 0]).astype(np.float32),
            (gy + flow[..., 1]).astype(np.float32),
            cv2.INTER_LINEAR)

        # bleed hard, residual low — the block moves, the detail doesn't
        frame = cv2.addWeighted(warped, 0.88, src, 0.12, 0)
    else:
        frame = src

    out.write(frame)
    prev_src = src
    prev_out = frame        # accumulate, so the bleed compounds

cap.release()
out.release()
print("moshed.mp4 written")
