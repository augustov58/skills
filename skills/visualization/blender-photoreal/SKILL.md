---
name: blender-photoreal
description: Builds photorealistic Blender stills and walk-through or animation videos from Python scripts, rendered headless with Cycles on the local NVIDIA GPUs. Includes a tested starter project with scanned-asset download, worn materials, conduit routing with a clash check, multi-GPU rendering and a video checker. Use when the user asks for a realistic 3D scene, render, animation, walk-through or fly-through, mentions Blender, or wants an electrical room, equipment, building space, vehicle or landscape visualised in 3D. Not for charts, SVG, UI mockups or browser three.js work.
---

# Photoreal Blender scenes

## Requirements

Linux, an NVIDIA RTX GPU with `nvidia-smi`, Blender 5.x on the `PATH` (tested on 5.3), `ffmpeg`, and Python 3 with `numpy` and `Pillow`. Adjust the path below if this skill is installed somewhere other than `~/.claude/skills/`.

## Start

```bash
bash ~/.claude/skills/blender-photoreal/new.sh ~/projects/my-scene && cd ~/projects/my-scene
python3 fetch.py --search "worn concrete" --type textures
python3 fetch.py tex:concrete_floor_worn_001:2k tex:brushed_concrete_03:2k   # the starter scene needs these two
blender -b --factory-startup -P scene.py -- --exposure 0.6                    # renders/hero.png
python3 grade.py renders/hero.png renders/hero_g.png 1 indoor                 # or outdoor
```

## Workflow

1. **Look at real photos first.** Image-search the actual subject and view several. Write down what is there: parts, proportions, what repeats, what is dirty, what is labelled. Working from memory gives wrong equipment.
2. **Technical subjects: check the governing rules** (for electrical, the `nec-core` skill if installed) for clearances, ratings and layout. Keep a list of what was not checked.
3. **Prefer scanned assets** for anything organic or complicated; model only what has no scan. Check asset names with `--search`.
4. **Build one realistic still.** Never show a grey blockout or bare primitives as progress: it reads as the result. Iterate at `--scale 50 --samples 64`; use `--border` for a detail.
5. **View the picture and list its faults against the photos**, then fix the worst. Repeat until the faults are small. Then show the user and get corrections *before* any video.
6. **Clash check must print 0** before showing anything with pipes, conduit or cable.
7. **Test the video small**: `bash render.sh test1 48 25 16`. Look at the contact sheet.
8. **Render it**: `bash render.sh final 240 100 96 0.85 indoor`, in the background. Estimate time from one full-size frame first: frames × seconds ÷ number of GPUs. Ask before a render over about 30 minutes.
9. **Report** what `check.py` measured, what you saw on the sheet, and what remains unchecked. You cannot watch it play; say so.

## What makes it look real

- **Wear**, in proportion: `painted()` gives chipped edges, streaks, low scuffs and dust. Clean surfaces are the most common complaint.
- **Clutter and small errors**: slightly crooked labels, taped notes, offcuts, a cord, a spool, uneven spacing.
- **Hierarchy**: real equipment has one or two large parts and many different small ones. Never repeat one part at one size.
- **Text that makes sense**: ratings, names and meter readings must agree with each other. Calculate them.
- **Camera**: eye height, 19–28 mm indoors, slight handheld movement, depth of field, motion blur, grain (`grade.py`).
- **Light** from things visible in the scene, plus a weak world light.

## Files in the template

| File | Use |
|---|---|
| `scene.py` | The scene. Replace what is between the markers |
| `kit.py` | `N` node shorthand; materials `surf painted photo_mat glow`; shapes `rbox cyl pipe text plane`; `face()` wall-local frame (X right, Y up, Z out); `prop()` one scanned model; `load()` + `scatter()` thousands of instances |
| `route.py` | `conduit()` with bends and couplings; `keep()` registers any other run, `solid()` a box, `clashes()` checks all |
| `studio.py` | `start()`, `world()` (colour, sky image, fog), `finish()` (cameras, `KEYS` walk-through, render) |
| `render.sh`, `check.py` | Frames across all GPUs, look, encode, then frame count, flicker, jumps, frozen frames, contact sheet |

`conduit()` needs materials named `emt` and `steel`. The clash check covers only what is registered: call `solid()` for every cabinet, duct and light, and `keep()` for hand-made pipes. It does not see hangers, straps, or a run crossing itself. After changing it, confirm it still catches a deliberate clash.

## Camera moves

`KEYS = [(frame, position, target), ...]`, 24 frames per second. The render prints the peak turning speed and warns over 45°/s, where labels smear. Hold about 1 second on anything meant to be read. Fix a warning by adding frames, not by reducing blur.

## Problems already solved

- **First render with a Bevel node (`painted()`) can sit for 75–100 s** compiling once. Allow a long timeout; later runs are fast.
- **Render looks unchanged**: the script failed and an old picture is there. Look for `Traceback` and a new `RENDERED` line.
- **Too dark**: raise `--exposure` before adding lights.
- **Tint has no effect on a scan**: several links leave the texture node; `load(tint=)` handles all of them.
- **Strange shapes around a scanned prop**: rig controls; `prop()` skips `wdg`/`wgt` objects. Filter others by name.
- **Flicker on glossy or carbon panels**: use a matte material there.
- **Animated numbers or textures smear**: round the frame in Scene Time node math.
- **Water drops on glass look like dirt**: refraction IOR about 1.2 plus a little normal-based emission.
- **Text invisible**: it is inside the plate; put it at least 0.2 mm in front.
