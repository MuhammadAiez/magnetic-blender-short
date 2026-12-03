import numpy as np, librosa, json, scipy.signal as sp
from scipy.ndimage import median_filter

SR, FPS, HOP = 48000, 30, 1600          # 48000 / 30 = 1600 exactly
BPM   = 150.0
BEAT  = 60.0 / BPM                       # 0.400
BAR   = 4 * BEAT                         # 1.600
N     = 624                              # 13 bars @ 30 fps

y, _ = librosa.load("magnetic.wav", sr=SR, mono=True)

# ---- tempo + phase lock to the 150 grid -------------------------------
tempo, beats = librosa.beat.beat_track(y=y, sr=SR, start_bpm=BPM, tightness=200)
phase = float(np.median(beats / SR - np.round(beats / SR / BEAT) * BEAT)) if len(beats) else 0.0

# ---- per-frame channels ----------------------------------------------
rms      = librosa.feature.rms(y=y, frame_length=2048, hop_length=HOP)[0]
onset    = librosa.onset.onset_strength(y=y, sr=SR, hop_length=HOP)
centroid = librosa.feature.spectral_centroid(y=y, sr=SR, hop_length=HOP)[0]
rolloff  = librosa.feature.spectral_rolloff(y=y, sr=SR, hop_length=HOP, roll_percent=0.85)[0]
flatness = librosa.feature.spectral_flatness(y=y, hop_length=HOP)[0]

S = np.abs(librosa.stft(y, n_fft=4096, hop_length=HOP))
f = librosa.fft_frequencies(sr=SR, n_fft=4096)

def band(lo, hi):
    m = (f >= lo) & (f < hi)
    return np.sqrt((S[m] ** 2).mean(axis=0))

sub   = band(30, 90)        # 808 body
kick  = band(45, 120)       # kick transient
mids  = band(300, 3000)
highs = band(6000, 16000)

def norm(x):
    x = np.asarray(x, float)
    lo, hi = np.percentile(x, 2), np.percentile(x, 98)
    return np.clip((x - lo) / max(hi - lo, 1e-9), 0, 1)

# ---- stutter-roll detector: onset density in a 0.5 s window ----------
dens = np.convolve((onset > np.percentile(onset, 85)).astype(float),
                   np.ones(15) / 15, mode="same")
roll = norm(dens)

# ---- silence / power-down -------------------------------------------
silent = rms < 0.004 * rms.max()
runs, s = [], None
for i, v in enumerate(silent):
    if v and s is None: s = i
    if not v and s is not None: runs.append((s, i)); s = None
if s is not None: runs.append((s, len(silent)))
power_down = max(runs, key=lambda r: r[1] - r[0]) if runs else (0, 0)

# ---- tape speed from the sub-band f0 ---------------------------------
b, a = sp.butter(4, [40 / (SR / 2), 220 / (SR / 2)], btype="band")
y_b  = sp.filtfilt(b, a, y)
f0   = librosa.yin(y_b, fmin=40, fmax=220, sr=SR,
                   hop_length=HOP, frame_length=4096)
f0   = np.nan_to_num(f0, nan=float(np.nanmedian(f0)))
ref  = float(np.median(f0[f0 > 0]))
speed = np.clip(f0 / ref, 0.05, 2.0)
speed = median_filter(speed, 5)

# ---- pitch-dive / spin-up events -------------------------------------
semis = 12 * np.log2(np.maximum(f0, 1e-3))
slope = np.gradient(median_filter(semis, 7))
dive   = slope < -1.2      # tape stop
spinup = slope >  1.2      # tape start

def events(mask, min_len=3):
    out, s = [], None
    for i, v in enumerate(mask):
        if v and s is None: s = i
        if not v and s is not None:
            if i - s >= min_len: out.append((s, i))
            s = None
    if s is not None and len(mask) - s >= min_len: out.append((s, len(mask)))
    return out

dives, spinups = events(dive), events(spinup)

# ---- tape clock: integrate speed, normalize to exactly 1.0 -----------
clock = np.cumsum(speed)
clock = (clock - clock[0]) / (clock[-1] - clock[0])   # 0 -> 1 over the loop
clock = clock % 1.0

# ---- spectrogram for the canyon --------------------------------------
D = librosa.amplitude_to_db(np.abs(librosa.stft(y, n_fft=4096, hop_length=HOP)), ref=np.max)
D = D[:128]                                            # 128 freq bins
D = np.interp(np.linspace(0, D.shape[1] - 1, N), np.arange(D.shape[1]), D.T).T
np.save("spectrogram.npy", D.astype(np.float32))

# ---- resample every channel to exactly N frames ----------------------
def fit(x):
    x = np.asarray(x, float)
    return np.interp(np.linspace(0, len(x) - 1, N), np.arange(len(x)), x)

ch = dict(rms=norm(rms), onset=norm(onset), centroid=norm(centroid),
          rolloff=norm(rolloff), flatness=norm(flatness),
          sub=norm(sub), kick=norm(kick), mids=norm(mids), highs=norm(highs),
          roll=roll, speed=norm(speed), semis=fit(semis),
          silent=fit(silent.astype(np.float32)),
          clock=fit(clock).astype(np.float32))
for k in list(ch):
    ch[k] = fit(ch[k]).astype(np.float32)

np.savez("channels.npz", **ch)
json.dump({"bpm": BPM, "phase": phase, "frames": N, "hop": HOP,
           "power_down": list(map(int, power_down)),
           "dives":   [list(map(int, d)) for d in dives],
           "spinups": [list(map(int, s)) for s in spinups]},
          open("channels.json", "w"), indent=2)

print("tempo", tempo, "| dives", dives, "| spinups", spinups, "| silent", power_down)
