# Owl mascot style

The mascot of the user's science puzzle game (maths, physics, chemistry): Athena's owl, a blue
owl in the Memoji-like look of `examples/fitness/character_memoji.py` (chosen 2026-11-27). Code:
`examples/puzzles/owl.py` (art, skeleton, bindings) and `examples/puzzles/owl_animations.py`
(idle, think, celebrate, oops). Keep this page and those files in step; ask before changing the
style.

## Rules

- **Memoji-like**: soft 3D shading with gradients from a lit to a shaded tone, light from the
  upper left; big expressive eyes with two catchlights; rounded shapes; soft cheeks.
- **Original design**: no outlines except the facial disc rim, the eye lids, brows, wing and belly
  feather marks.
- **Athena's sign**: an olive sprig with two olives on the right of the head. Keep it.
- Front view, standing on a soft floor shadow, transparent background for the game.

## Palette (lit, base, shaded)

| Part | Colours |
|---|---|
| Head and body feathers | `#74bcff` `#2f86f0` `#1a52b0` |
| Wings | `#4b98f2` `#236bd0` `#153f90` |
| Ear tufts, eye rings | `#5aa8f8` `#2a78e0` `#17469c` |
| Facial disc, belly, eye covers | `#ffffff` `#e6f1ff` `#b9d4f6` |
| Beak, feet | `#ffe08a` `#f5b93a` `#c98516` |
| Iris | `#ffd24f` to `#e3870f`; pupil `#1b1d33` |
| Lines (brows, lids, lashes, happy eyes) | `#123a80` |
| Belly chevrons | `#a8c7f0` |
| Olive leaves / stem / fruit | `#a9c95a` `#7d9c35` `#56701f` / `#5f7a27` / `#7d8f45` `#4d5e26` |

## Proportions (page 400 × 440, floor at y 410)

- Head: ellipse 97 × 85 at (200, 170), bigger than the body (chibi). Facial disc: a heart-shaped
  mask around both eyes. Eyes at (166, 182) and (234, 182): ring 30 × 32, white 26 × 28, iris
  20 × 21, pupil 11.5 × 12.
- Body: egg from y 236 to 406, 148 wide; belly from y 272 to 396.
- Wings hang from the shoulders (142, 266) / (258, 266) to y about 362.
- Feet: three round toes each at x 178 / 222, on top of the body's bottom edge.

## Rig

Skeleton "Owl", 10 bones: `root` (at the floor; move it in y to jump) → `body` → `head` →
`gaze` (iris, pupil, catchlights: move it in x / y about ±6 to look around), `brow_l` / `brow_r`
(start at the inner end: positive `rotation` lifts the outer end of `brow_l`; negative of
`brow_r`), `tuft_l` / `tuft_r`; `wing_l` / `wing_r` from `body`. Left and right are as seen on
screen. The feet are bound to `root`, so they stay on the floor unless the owl jumps.

## Expressions

- `closed_eyes` (blink) and `happy_eyes` (^ ^) are hidden at rest; show them with visibility
  keys. Their covers hide the eye ring, white, iris and lid.
- Wings: positive `wing_l` and negative `wing_r` rotation swing them outwards and up (140 puts
  them beside the head); `wing_r` about +104 brings its tip under the beak (thinking).

## Animations (20 fps, `loop` and `close_loop` on)

| Name | Frames | What it shows |
|---|---|---|
| `idle` | 48 | breathing sway, a look to the side, a blink |
| `think` | 40 | head tilted, wing under the beak, eyes up, one brow raised, tapping |
| `celebrate` | 30 | crouch, jump with wings up and ^ ^ eyes, land; the shadow fades in the air |
| `oops` | 30 | worried brows, eyes down, a small head shake, a blink |
