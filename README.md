# MAGNETIC

**A production playbook, plus the working scripts, for a hyper-real seamlessly looping Blender short built from a single sound clip.**

Every visual in the film is derived from the audio: analysis produces per-frame number arrays, and those arrays drive the geometry. Nothing is keyframed by hand.

**Live demo:** https://muhammadaiez.github.io/magnetic-blender-short/

---

## What this is

Two things in one repository:

1. **A single-file web playbook** (`index.html`) documenting a ten-stage pipeline from one sound clip to a verified seamless loop, with an interactive canvas demo of the shot map.
2. **The real scripts** behind that pipeline (`scripts/`), extracted verbatim from the same source material: audio analysis, Blender scene construction, the per-frame driver, optical-flow datamosh, grading, and the loop verification.

## Quick start

Nothing to install just to read the playbook:

```bash
git clone https://github.com/MuhammadAiez/magnetic-blender-short.git
cd magnetic-blender-short
```

Open `index.html` in a browser, or serve it:

```bash
python -m http.server 8000
```

The page has no build step, no CDN dependencies, and no local asset references, so `file://` works too.

## The core idea

Timing a music-driven animation is hard because the structure of the audio and the structure of the cut live in two different worlds. This pipeline ties them together with one rule:

> **Analyse the sound first, then derive every animation channel from that analysis.**

The payoff is that the loop point becomes a property of the audio rather than a guess. The tape clock integrates playback speed and is normalised to advance exactly `1.0` over 624 frames, so the seam closes by construction and is then verified numerically by `seam_check.py`.

## Pipeline stages

| Stage | Section | What it covers |
|---|---|---|
| 00 | Foundation | Locked specs: 150 BPM, 13 bars, 20.800 s, 624 frames @ 30 fps |
| 01 | Sound | Producing the source clip |
| 02 | Analysis | Beat grid, onsets, sub-band `f0`, tape-speed integration, spectrogram |
| 03 | Choreography | Turning analysis arrays into per-frame animation channels |
| 04 | World | Blender scene: ferrofluid hero, spectrogram canyon, liquid-metal eye |
| 05 | Structure | Mapping the trip onto song structure, frame ranges by beat |
| 06 | Loop | Hooking the end to the start, then proving the seam |
| 07 | Render | Cycles, AgX, hero-only motion blur, resumable chunks |
| 08 | Post | Optical-flow datamosh, chroma split, grain, grading |
| 09 | Delivery | H.264 High, 25 Mbps, AAC 320k, `+faststart` |

## Scripts

| File | Role | Produces |
|---|---|---|
| `scripts/analyze.py` | Analyse audio into per-frame channels | `channels.npz`, `channels.json`, `spectrogram.npy` |
| `scripts/build.py` | Construct the Blender scene from scratch | `scene.blend` |
| `scripts/drive.py` | Per-frame handler: arrays in, geometry out | - |
| `scripts/mosh.py` | Optical-flow pixel bleeding on chosen cuts | `moshed.mp4` |
| `scripts/post.sh` | Grade and encode | `final.mp4` |
| `scripts/seam_check.py` | Measure and assert the loop seam | ratio + assertion |
| `scripts/render.sh` | Resumable headless render chunks | `render/f_*.png` |
| `scripts/run.sh` | The whole chain, in order | - |

Supporting files:

- `prompts/` - the three Suno prompt texts used to generate the source clip (style, exclude, structure tags).
- `examples/channels.json` - the expected shape of the analysis output.

## Requirements

To run the pipeline, not just read it:

- **Python 3** with `numpy`, `scipy`, `librosa`, `opencv-python` (`cv2`).
- **Blender 4.x** with Cycles and a GPU suitable for OptiX (CPU will work, far slower).
- **FFmpeg** built with `libx264`.
- **The input audio** `magnetic.wav` at 150 BPM - not included in this repo, see Known gaps.

## Running it

The intended order, as encoded in `scripts/run.sh`:

```bash
python3 analyze.py          # audio -> channels.npz, channels.json, spectrogram.npy
blender -b -P build.py      # scene.blend
blender -b scene.blend -P drive.py -o //render/f_ -f 0-623
ffmpeg -framerate 30 -i render/f_%04d.png -c:v libx264 -crf 12 render_nograin.mp4
python3 mosh.py             # datamosh pass
bash post.sh                # grade + encode final.mp4
python3 seam_check.py       # asserts the loop ratio is under 1.0
```

## Project structure

```
magnetic-blender-short/
|-- index.html              # the full playbook + canvas tape-clock demo (single file)
|-- README.md
|-- LICENSE                 # MIT
|-- scripts/
|   |-- analyze.py
|   |-- build.py
|   |-- drive.py
|   |-- mosh.py
|   |-- seam_check.py
|   |-- render.sh
|   |-- post.sh
|   `-- run.sh
|-- prompts/
|   |-- suno-style.txt
|   |-- suno-exclude.txt
|   `-- suno-structure.txt
`-- examples/
    `-- channels.json
```

## Verification status

Being precise about what has and has not been checked:

- All five Python scripts **compile cleanly** (`python -m py_compile`), so they were extracted without corruption.
- The **web page is live and returns HTTP 200**, with zero external references and no missing local assets.
- The **Blender pipeline has not been executed end-to-end** during publishing - it requires Blender, a GPU, and the source audio, none of which were part of the recovery process. Treat the render path as documented-and-plausible rather than verified-in-this-repo.

## Known gaps

- **`plot_check.py` is missing.** `run.sh` calls it to eyeball the spectrogram and event spans, but that script did not survive in the source material. It is referenced, not included - it is not invented here.
- **`magnetic.wav` is not included.** You need your own clip at 150 BPM for the numbers to line up; the analysis assumes that tempo.
- **No `.blend` file.** `build.py` constructs the scene procedurally, so there is nothing to download - but that also means the scene exists only after you run it.
- The tape-clock demo in the browser is a **synthetic visualisation of the clock algorithm**, not a render of the actual film.

## Technical notes on the page

- One file, ~79 KB: markup, CSS, and a 2D canvas demo.
- No CDN scripts, no web fonts, no build step, no package manager.
- Twelve sections with anchor navigation; responsive; dark, single-hue magma palette.
- Needs only `canvas.getContext("2d")` and `requestAnimationFrame` - any current Chrome, Edge, Firefox, or Safari.

## Provenance

Recovered from the author's DeepSeek chat archive (conversations spanning 2025-2026), where it was developed as a working production plan. Personal account data was stripped during recovery; no email, phone, or account identifiers appear in this repository. The scripts are reproduced as written in that archive, not re-authored.

## License

MIT - see [LICENSE](LICENSE). If you would prefer a different license, that is a one-file change.
