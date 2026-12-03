# MAGNETIC

**A production playbook for a hyper-real, seamlessly looping Blender short built from a single sound clip.**

This is a single-file, dependency-free web page that walks through the entire pipeline - from choosing a sound source to delivering a loop - and ships a live **canvas "tape clock" demo** that maps the finished cut shot by shot.

**Live demo:** https://muhammadaiez.github.io/magnetic-blender-short/

---

## Why this exists

Timing a music-driven animation is hard because the structure of the audio and the structure of the cut live in two different worlds. This playbook ties them together with one idea: **analyse the sound first, then derive every animation channel from that analysis**, so the loop point and the visual rhythm are consequences of the audio rather than guesses.

It is written as a sequence of locked stages. Each stage has its own spec, its own tool, and its own reason to exist before the next one starts.

## Quick start

There is nothing to install and nothing to build. The page is one self-contained HTML file.

```bash
git clone https://github.com/MuhammadAiez/magnetic-blender-short.git
cd magnetic-blender-short
```

Then either open `index.html` directly in a browser, or serve it locally:

```bash
python -m http.server 8000
# then visit http://localhost:8000
```

A local server is only needed if you prefer a proper origin; the file has no fetch calls and no local asset references, so `file://` works fine.

## What's inside

The guide is organised into ten stages, plus a preview and a reference section.

| Stage | Section | What it covers |
|---|---|---|
| 00 | Foundation | Locked specs before anything is generated |
| 01 | Sound | Making the source clip |
| 02 | Analysis | Reading the audio with math - band energy, transients, onsets |
| 03 | Choreography | Turning analysis into per-frame animation channels |
| 04 | World | Building the scene in Blender |
| 05 | Structure | Mapping the trip onto song structure |
| 06 | Loop | Hooking the end to the start so the loop is invisible |
| 07 | Render | Hyper-real look: sampling, denoise, pass budget |
| 08 | Post | Glitch passes keyed to the analysis |
| 09 | Delivery | Container, codec, loop-safe encoding |
| - | Preview | The interactive tape-clock demo |
| - | Reference | File manifest and the locked magma-only palette |

## The tape-clock demo

The **Preview** section runs a small 2D canvas animation that treats the finished cut like a tape deck. It renders:

- a frame counter and a running clock,
- the current playback speed,
- the transport state,
- the active shot index, derived from the same shot map the playbook defines.

The animation is driven by `requestAnimationFrame` against a plain 2D context. No WebGL, no three.js, no external libraries - any CDN-shaped dependency would break the "open it and it works" promise.

## Technical notes

- **One file.** All markup, styles, and behaviour live in `index.html` (~77 KB).
- **No dependencies.** No CDN scripts, no web fonts, no build step, no package manager.
- **No missing assets.** There are no local image, video, or audio references, so nothing can 404.
- **Twelve sections**, all self-contained, with a smooth-scrolling anchor navigation.
- **Responsive** layout with a dark, print-inspired visual system and a restrained single-hue palette.
- **Accessible-by-default structure**: semantic headings, readable contrast, no motion that cannot be skipped.

## Project structure

```
magnetic-blender-short/
|-- index.html    # the entire site: markup, CSS, and canvas demo
|-- README.md     # this file
`-- LICENSE       # MIT
```

## Browser support

Any current version of Chrome, Edge, Firefox, or Safari. The page needs only `canvas.getContext("2d")` and `requestAnimationFrame`, both of which are long-settled platform features.

## Provenance

Recovered from the author's DeepSeek chat archive (conversations spanning 2025-2026), where it was developed as a working production plan rather than a marketing page. Published here as a standalone, runnable artifact. Personal account data was stripped during recovery; no email, phone, or account identifiers appear in this repository.

## Scope and honest limitations

- This is the **playbook and its demo**, not the Blender project file itself. There is no `.blend` in this repo.
- The tape-clock demo is a visualisation of the shot map, not a renderer of the final short.
- The stages describe a specific locked pipeline; treat them as a strong default, not the only way to build a loop.

## License

MIT - see [LICENSE](LICENSE). If you would prefer a different license, that is a one-file change.
