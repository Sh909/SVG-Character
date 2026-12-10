# Fitness character style

The chosen style (2026-11-18) for the exercise characters of the user's iOS fitness app (a
second, Memoji-like design is saved too: last section). Every
new exercise uses this character and these rules. The code is
`examples/fitness/character.py` (art, skeleton, bindings, `symmetric_pose`); each exercise is a
small script beside it, such as `examples/fitness/jumping_jacks.py`. Keep this page and that file
in step.

Styles tried and turned down: a soft-shaded version closer to the reference picture, iOS flat with
gradients, and colourful liquid glass. The user chose **flat iOS with solid colours**.

## Rules

- **Flat, solid colours only**: no gradients, no transparency in the art, no outlines, no
  highlights. Volume comes from a second, darker solid colour (the right side of the tank top),
  never from a gradient.
- **iOS system colours** (table below). Nothing else without asking.
- **Rounded, friendly shapes**: limbs are capsules (round-capped strokes), hands are circles,
  shoes and neck are pills, the tank top has rounded corners.
- **No face**: a plain head with ears and a hair cap. No eyes, mouth or nose.
- **Front view**, standing on a light floor shadow. Transparent page background; exports for the
  app are transparent (APNG / PNG frames); the GIF preview uses white.

## Palette

| Part | Colour | Note |
|---|---|---|
| Skin (face, chest, arms, legs, hands) | `#f5c5a3` | |
| Skin shade (neck, ears) | `#e3a986` | |
| Hair | `#2c2c2e` | iOS label dark |
| Tank top | `#0a84ff` | system blue |
| Tank top shade | `#0068d6` | right side only |
| Shorts | `#3a3a3c` | graphite |
| Accent (shorts stripes, soles) | `#30d158` | system green |
| Shoes | `#ffffff` | |
| Toe caps, floor shadow | `#e5e5ea` | light grey |

## Proportions (page 400 × 480, centre x = 200)

- Head: ellipse 28 × 30 at (200, 78); ears 5 × 7; hair cap from y 45 to 76.
- Neck: pill 20 × 34. Tank top from y 126 to 245, about 64 wide.
- Arms: upper arm 21 wide, forearm 20, hands circles of radius 12. Shoulders at x 171 / 229,
  y 142.
- Legs: 24 wide all along (no step at the knee). Hips at x 186 / 214, y 262; ankles at y 418;
  the legs stay slightly apart so the shoes do not touch.
- Shoes: pill 33 × 27 with a 9 px light grey toe cap and an 8 px green sole; floor at y about 435.

## Rig

Skeleton "Body", 11 bones: `hips` (root: move it in y to jump or crouch) → `spine` → `head`;
`upper_arm_l/r` → `forearm_l/r` from the spine; `thigh_l/r` → `shin_l/r` from the hips. Left and
right are as seen on screen. Rigid bindings: shorts to `hips`; chest, tank top and neck to
`spine`; the shorts legs and stripes to the thighs; shoes to the shins; hands to the forearms.

## Building pieces so joints never show a seam

- A limb segment is a round-capped stroke from joint to joint, bound to its bone: it turns around
  its cap's centre, so the next segment's cap always covers the joint.
- Use the same width on both sides of a joint (or 1 px less), so no step shows.
- Draw what a joint hides under it: thighs under the shorts, arms over the tank top.

## Animation conventions

- 20 fps; one repetition of the exercise per loop, `loop` and `close_loop` on.
- Poses are offsets from rest; `symmetric_pose(arm, forearm, leg, shin, hips_y)` mirrors left and
  right (positive swings the limbs outwards, `arm` 150 puts the hands over the head, negative
  `hips_y` lifts the body).
- When the legs spread, push `hips_y` down a little so the feet stay on the floor; counter-rotate
  the shins (`shin`) to keep the shoes flat.
- The floor shadow fades to about 0.45 opacity while the feet are in the air (the only
  transparency, and only in the animation).

## Memoji-like design (saved, 2026-11-18)

`examples/fitness/character_memoji.py` and `jumping_jacks_memoji.py` build an original
Memoji-like version: big head (chibi proportions), a face with eyes, catchlights, brows, nose,
an open smile and cheeks, and soft 3D shading (gradients from a lit to a shaded tone; limbs shaded
across like cylinders). Same outfit colours and the same bone names, so `symmetric_pose` works on
it. The user likes it and asked to keep it as a second saved design. It breaks the "flat, solid
colours" rules on purpose: the flat character above is still the one the user said they will use
for the app later, so ask which one before starting new exercises. With its big head and short
arms, raised arms need a wide V (`arm` about 125, `forearm` about 27) to keep the hands off the
face; the eyes blink with `closed_eyes` visibility keys.

## Side view and the exercise catalogue (2026-11-19)

- `examples/fitness/character_side.py`: the flat character in profile, facing right. Far arm and
  leg in `SKIN_SHADE`, far shorts leg `#2c2c2e`, far shoe light grey; feet have bones
  (`foot_near/far`) so shoes stay flat. Bones: `hips` → `spine` → `head`,
  `upper_arm_near/far` → `forearm_*`, `thigh_near/far` → `shin_*` → `foot_*`.
- `examples/fitness/posing.py`: poses by absolute screen angles, two-bone IK (`Ik(target, bend)`),
  `plant` (put a bone point somewhere) and `ground` (the body's lowest point on the floor, `FLOOR`
  435); every frame is solved from eased key poses, so planted hands and feet do not slide.
- `examples/fitness/exercises.py`: 75 exercises (one per type; left / right pairs are one, the app
  flips the image), from the user's screenshots (kept outside the repository). Merged as the same
  movement: arm circles / rotations / reverse circles; sumo / pile squat. Props use iOS greys
  (`#d1d1d6` walls, chair, box, door; `#c7c7cc` edges) and floor exercises lie on a `#e5e5ea` mat.
- `examples/fitness/build_all.py OUT [--only …] [--preview DIR] [--projects DIR]`: one transparent
  APNG per exercise, all on the same canvas (`REGION` -80, -40, 560 × 490 at @2x = 1120 × 980) and
  floor line. The user's built set is kept outside the repository.
- Side-view limits: hand width (wide / diamond push-ups) and sideways moves (fire hydrant, Russian
  twist) can only be suggested; the front view turned on its side does the side planks, side-lying
  leg raises and the lying butterfly.

## Memoji exercise set (2026-11-19)

The user asked for every exercise with the Memoji-like character, precise enough for an exercise
app. `examples/fitness/memoji_fitness.py` puts the Memoji face, hair and 3D shading on an athletic
body with real proportions (wrist at hip height: upper arm 64, forearm 56; thigh 80, shin 74; head
34 x 37, a little bigger than the flat one but not chibi: the chibi head and short limbs made
push-ups, lying poses and grips anatomically impossible). The chibi design stays untouched.

`build_all.py --style memoji --projects DIR` writes the APNGs and one `.chrproj` per exercise
(the user keeps them outside the repository, in a `Memoji` folder with a `Proyectos` subfolder).
`build_all.py --check` runs `posing.check` on every frame: knees, elbows, ankles, hips and neck
within human ranges (side view), nothing through the floor (feet modelled as the shoe), nothing
floating on the mat, and every hand or foot reaching what it holds. All 75 pass, and every one was
also reviewed by eye. Solver rules learnt on the way: ease joints (local angles), not world
angles; the pelvis turns with the torso; hands grab with `grab` (hand centre on the target);
stepping feet lift (no sliding); planted feet rest on the floor through `toes_on_floor`.
