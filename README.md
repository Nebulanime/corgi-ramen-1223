# Zero-G Ramen Break, Earth in the Window

[![make.fun bounty](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/Nebulanime/corgi-ramen-1223/rank.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)
[![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/Nebulanime/corgi-ramen-1223/reward.svg)](https://make.fun/bounty/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8)

A cheerful, chubby corgi astronaut floats in zero gravity inside a cozy
spacecraft cabin, slurping instant ramen. Ears poke up inside a clear glass
bubble helmet, eyes squeezed shut with happiness, tongue out, rosy cheeks.
One paw lifts a big swirl of wavy noodles with chopsticks from a floating
red ramen cup — strands arc upward in zero-G all the way to its mouth while
steam curls and just a few broth droplets, a small narutomaki slice by the
cup, a halved egg and peas drift around in
zero-G. The other paw waves, tiny legs kick, and the tail wags behind a
white spacesuit complete with chest control panel, blank mission patch,
backpack life-support box and a coiled tether cord.

Behind the corgi, a big riveted porthole window overlooks Earth: blue
planet curve, green continents, white cloud swirls, a glowing atmosphere
rim, a starfield and a small moon. Cool blue window light meets warm cabin
light across gradient wall panels, blinking panel lights and a drifting
spoon. The image is completely wordless —
every label and button is blank.

## How to run

Requires Python 3. Pillow 13.0.0 is vendored as a single `.whl` file
(`vendor/pillow-13.0.0-cp313-cp313-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl`)
because the grader's pinned Python 3.13 image has no Pillow installed.
At runtime, if `import PIL` fails, `main.py` extracts that wheel with
`zipfile` to `/tmp/pillow-vendor` (only if `PIL/__init__.py` is missing
there) and inserts `/tmp/pillow-vendor` at the front of `sys.path`
before importing PIL, so no install step is needed:

```bash
python3 main.py
```

This writes a deterministic 1024×1024 PNG to `/output/entry.png`.
The scene is drawn entirely in code (Python standard library + Pillow
only, seeded random, no network or time input), supersampled at
2048×2048 and downscaled with LANCZOS, with soft blurred shadows and
glows and a subtle vignette for an editorial finish. The noodle slurp
is drawn as several thin, separated pale strands bent upward in a
floating arc, chopsticks pinching the lifted swirl over the paw, and
Earth's continents as three large soft landmasses under sparse cloud wisps. Saving
is size-guarded: the optimized PNG is encoded first, and only if it
approaches 1 MiB does it fall back to an adaptive 256-color palette
with no dithering, so the output stays well under 1 MiB.

## Technique notes

- Layered depth stack (cabin → porthole/Earth → props → corgi → ramen →
  floating food), RGBA overlays with Gaussian-blurred shadows and glows.
- One consistent lighting story: warm cabin light from the upper left,
  cool blue rim light from the window on the right.
- Palette: deep navy/teal cabin, warm orange corgi, white suit, red cup,
  blue Earth — bold silhouettes that stay readable at thumbnail size.
- Same seed every run, so the output PNG is byte-stable across renders.
