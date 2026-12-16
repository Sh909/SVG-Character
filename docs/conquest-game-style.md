# Conquest game: art direction and asset list

Instructions for creating the assets of the user's real-time conquest game in Character Editor,
for building the game afterwards. Read it whole before making an asset; keep it up to date when
the user approves a change; ask before changing the style.

## 1. The game this art is for

The user wants a game **in the genre of LandGrabbers** (Nevosoft, 2011): a casual, real-time
"send your troops" strategy game. What we take from it is the **genre and its mechanics**, which
are common to many games (Galcon, Mushroom Wars, Dragon Swarm). **Its art is not copied**: no
traced screenshots, no copied palette, buildings, units, logos or names. Everything below is an
original design for this project.

What the reviews say about LandGrabbers (sources at the end), as the reference for which assets
are needed:

- **Core loop**: every owned building slowly fills with troops. Tap one of yours, then a neutral
  or enemy building, and half its troops march out along the ground. If they outnumber the
  defenders, the building changes owner and starts producing for you. The more you expand, the
  more fronts you must defend. Win by taking every enemy building.
- **Building types**: troop-producing houses, **watchtowers** (produce nothing, hold troops and
  shoot at passing enemies), **stables** (troops become twice as fast / cavalry), an
  **armoury** (troops twice as strong) and **castles** (the factions' main fortresses).
- **Upgrades**: a building is upgraded by spending troops; upgrades raise capacity, production
  and attack.
- **Units**: foot soldiers (stocky, "dwarf-like") and faster **cavalry** that counters towers.
- **Powers**: "artifacts of the ancients", spells with a cost and big area effects.
- **Worlds**: forest, desert, snow / ice, lava and islands, several levels each; three
  difficulties and star ratings for a time limit.
- **Tone**: bright, cheerful, colourful, light-hearted medieval, **no gore** (troops cheer when
  they set off; defeated ones vanish in a puff).

## 2. Visual style (original)

**"Toy diorama"**: chunky, rounded medieval buildings and short, big-headed soldiers, as if made
of painted wood and clay, seen on a bright tabletop map.

- **Camera**: 3/4 top-down (about 35° from the top), orthographic. Buildings show their front and
  roof; the ground is seen from above. Every asset uses the same angle: fronts face down-screen,
  roofs lean back. Ground ellipses (shadows, plots, rings) are squashed 2 : 1.
- **Light**: from the **upper left**. Each material has three solid tones: **light** (faces
  turned up-left and roof tops), **base**, **shade** (right-hand and lower faces). Solid colours,
  no gradients, except water and glows (section 4).
- **Outline**: every object has a **dark outline of its own colour** (not black): 3 px at the
  design size, round joins and caps, drawn as a stroke on the silhouette only. Inner details use
  2 px lines in the shade tone or no line. Outlines keep the art readable at phone size.
- **Shadow**: one flat ellipse under each object, `#1b2430` at 25 % opacity, offset 4 px to the
  lower right. No other shadows.
- **Shapes**: chunky and soft. Corners rounded (radius 4–8 px), walls slightly tapered, roofs
  overhang, nothing thinner than 4 px. Exaggerate the parts that tell what a building is (the
  tower's height, the stable's horseshoe sign, the armoury's anvil and chimney).
- **Readability first**: silhouette by type, colour by owner. A building's type must be
  recognisable in grey, and its owner from across the map.
- **Faction colour lives on the roof, flag and banner only**. Walls, wood and stone stay neutral
  so one building works for every faction (section 6).
- **Details**: few and big. A window is a rounded dark rectangle with a 2 px light sill; no brick
  patterns, only 2–4 stones per wall in the shade tone.

## 3. Sizes and grid

The art is designed at **2× design size** (the numbers below) and exported at 1× and 2×.

| Asset | Footprint on the map (design px) | Canvas (design px) |
|---|---|---|
| Small building (house, tower L1, stable, armoury) | plot ellipse 160 × 80 | 256 × 256 |
| Castle | plot ellipse 240 × 120 | 384 × 384 |
| Foot soldier | 22 px wide at the feet | 64 × 80 (about 70 tall) |
| Cavalry | 56 px long | 112 × 96 |
| Tree / rock / bush | 40–120 px | fitted |
| Troop badge | 56 × 36 pill | 64 × 48 |

- The **anchor** of every building and unit is the centre of its ground contact (the middle of
  the plot ellipse, the point between a soldier's feet). Put it at the same place on every canvas
  (buildings: x = centre, y = canvas height − 48; units: x = centre, y = canvas height − 8) so the
  engine places everything with one rule.
- Buildings grow **upwards** with each level, never wider than their plot (a castle is the only
  bigger plot).

## 4. Palette

### Factions

Each faction colour has light, base and shade tones, plus a **sign** on its flag so colour-blind
players can tell factions apart.

| Faction | Light | Base | Shade | Outline | Flag sign |
|---|---|---|---|---|---|
| Player (blue) | `#7fb8ff` | `#3a7ee8` | `#2556b0` | `#173a78` | circle |
| Enemy 1 (red) | `#ff8f7a` | `#e2483a` | `#a92f27` | `#6e1d18` | triangle |
| Enemy 2 (orange) | `#ffc07a` | `#f08a2a` | `#b85f14` | `#6e3608` | square |
| Enemy 3 (purple) | `#c7a1ff` | `#8a58d8` | `#5e37a3` | `#3c2169` | diamond |
| Neutral (bare) | `#eae6dc` | `#c9c2b2` | `#9a917f` | `#5c5546` | none, white rag flag |

### Materials (light, base, shade, outline)

| Material | Light | Base | Shade | Outline |
|---|---|---|---|---|
| Stone walls | `#eee7d8` | `#cfc4ad` | `#a1957d` | `#5f5646` |
| Wood (beams, doors, fences) | `#e3ac70` | `#b97a42` | `#87552b` | `#4d301a` |
| Thatch (neutral roofs) | `#f3d98a` | `#d9b45a` | `#a9843a` | `#634a1c` |
| Metal (helmets, blades, armour) | `#f1f5f8` | `#bcc7cf` | `#84939e` | `#46525c` |
| Gold (trim, coins, stars) | `#ffe58c` | `#f4b937` | `#c27f14` | `#7a4d08` |
| Skin | `#ffd9b8` | `#f0b48a` | `#c88761` | `#7a4a33` |
| Leather, horse brown | `#c98f5e` | `#9c6338` | `#6e4222` | `#40250f` |
| Windows and doorways | – | `#3a3040` | – | – |
| Smoke, dust | `#ffffff` | `#e8e3da` | `#bdb5a8` | none |

### Biomes

| Biome | Ground (light / base / shade) | Accents |
|---|---|---|
| Forest meadow | `#b6e07a` `#86c450` `#5f9d38` | foliage `#74c04e` `#45963a` `#2b6b2c`; trunks = wood; flowers `#fff3a8` `#ff9fb2` |
| Desert | `#fbe6ad` `#eccb80` `#c9a45d` | rock `#e3a874` `#c27d4c` `#8f5634`; cactus `#9fcf6a` `#5f9a44`; palm leaves `#8fcf5a` |
| Snow and ice | `#ffffff` `#e6f0f8` `#bccfe2` | ice `#c9f0ff` `#8fd3ef` `#5aa6cf`; pines `#5f9a7a` `#3c7560` `#24503f` |
| Lava | `#7a6670` `#584850` `#3a2e35` | lava `#fff09a` `#ffb03a` `#ff6a2a` `#d6331e`; ash `#9b8f94` |
| Islands | sand `#fbefc6` `#eed79a` `#cdb070` | water `#8fe1f2` `#4cb7dd` `#2f8cc0`, deep `#226aa0`; foam `#ffffff`; grass as forest |
| Roads (all) | `#e8cf9f` `#cdaa74` `#a3824f` | stepping stones = stone |

### UI

| Use | Colour |
|---|---|
| Panel fill / outline | `#fff8ec` / `#3b2f2a` |
| Text on light | `#2a2230` |
| Text on colour | `#ffffff` with a 3 px outline in the faction outline colour |
| Positive / negative | `#5cc25a` / `#e2483a` |
| Gems (premium) | `#9ff3ff` `#36c6e8` `#1f86b8` |

Glows and water may use a two-stop gradient between the light and base tones. Everything else is
solid colour.

## 5. Asset list

Names are `snake_case`; the parts inside each asset are named as listed, because the scripts,
the faction tinting and the engine look them up by name.

### 5.1 Buildings

Every building has **three levels**. L1 is mostly wood and thatch with a faction ridge on the
roof, L2 adds a stone base, a faction roof and faction shutters, and L3 adds towers, gold trim and
a bigger flag. The type must read at every level.

| Building | Role in the game | Silhouette (what makes it recognisable) |
|---|---|---|
| `house` | Produces foot soldiers | Wide cottage, steep roof, chimney with smoke, round door; L3 becomes a two-storey hall |
| `tower` | Holds troops, shoots passers-by, produces nothing | Tall and narrow, the tallest small building; crenellated top, slit windows; L3 has a crystal or brazier on top (shots start there) |
| `stable` | Turns its troops into fast cavalry | Long and low barn, half-open front with a horse head, big horseshoe sign over the door, hay bales |
| `armoury` | Makes its troops stronger | Square forge, anvil at the front, wide chimney with an orange glow, shield and crossed swords sign |
| `castle` | A faction's capital: produces faster, strongest defence | Bigger plot, keep with two corner towers and a gate, the biggest flag; L3 adds a second ring of wall |
| `shrine` (optional) | Charges the artifacts | Small round temple with a floating gem; neutral stone, the gem in faction colour |

Each building is drawn once with its parts named in this order, back to front:

`shadow` · `plot` (squashed ellipse of trodden ground) · `back` (walls behind) · `body` (front
walls, door, windows) · `roof_tint` (faction-coloured roof tiles, drawn in the **base faction
tones of blue**) · `roof` (neutral parts of the roof: ridge, chimney) · `flag_pole` · `flag_tint`
(the flag) · `flag_sign` (white faction sign) · `details` (sign boards, anvil, hay) · `fx_anchor`
(an invisible 4 × 4 rect where smoke, shots and the troop badge come from).

States to animate (on bones or meshes, see section 7):

| Animation | Frames at 12 fps | What moves |
|---|---|---|
| `idle` | 12, loop | The flag waves (mesh on the flag), the chimney smoke rises and fades |
| `produce` | 6 | A small bounce of the whole building (scale 1 → 1.04 → 1), a puff from the door |
| `hit` | 6 | A quick shake left and right, dust puffs at the base |
| `captured` | 10 | The flag drops and the new one pops up (scale 0 → 1.2 → 1); white star burst |
| `upgrade` | 12 | Scaffold flash: squash, white flash on the outline, gold sparkles, pop to the next level |

### 5.2 Units

Short and chunky: the head is about **40 %** of the height, with big hands and feet and no
visible faces apart from two dot eyes and a nose under the helmet (cheerful, never grim). The
faction colour is on the **plume, tunic, sleeves, pennant and shield**.

| Unit | Description | Bones |
|---|---|---|
| `footman` | Round helmet with nose guard and a faction plume, tunic, round shield with the faction sign on the front arm, a spear with a faction pennant held upright behind | `root`, `body`, `head`, `arm_back` (spear), `arm_front` (shield), `leg_back`, `leg_front` |
| `cavalry` | The same soldier on a short, round pony with a mane; lance with a small pennant | Rider bones as above plus `horse_body`, `horse_head`, `leg_fl`, `leg_fr`, `leg_bl`, `leg_br`, `tail` |
| `archer` (optional, tower garrison) | Hood instead of a helmet, bow; only seen on tower tops | as `footman`, the bow on `arm_front` |

Units are seen from the side (3/4), walking to the right; the engine flips them to walk left.

| Animation | Frames at 12 fps | Notes |
|---|---|---|
| `walk` | 8, loop | Bouncy, the head bobs 2 px; the shield swings |
| `run` / `gallop` | 6, loop | Cavalry: legs in a rocking-horse gallop, the mane and pennant trail |
| `attack` | 6 | Small jump and forward swing; the weapon tip gets a white smear shape |
| `cheer` | 8 | Arms and weapon up (the "hooray" as troops set off and when a building is won) |
| `vanish` | 6 | A defeated unit squashes, then a white puff with stars: **no blood, no corpses** |

Large armies are many small units, so a unit at 1× must read at **32 px tall**: test it (section
8).

### 5.3 Map and terrain

Levels are **painted maps put together from modular pieces**, not a square tile grid: the
buildings sit on plots joined by roads.

For each biome (`forest`, `desert`, `snow`, `lava`, `islands`):

- `ground_<biome>`: a 1024 × 1024 seamless fill (base tone with soft light and shade blobs, a few
  tufts, pebbles or cracks); the engine tiles it.
- `patch_<biome>_1..4`: irregular blobs in the light or shade tone to break the repetition.
- `edge_<biome>`: the border of the playable land (cliff front in the shade tone with a top lip
  in the light tone; on islands: sand then foam then water), as straight, inner-corner and
  outer-corner pieces that join at the same height.
- `road_<biome>`: straight, curve and fork pieces, 48 px wide (desert: sand track; snow: trodden
  snow; lava: stepping stones over cracks).
- Props, 6–10 per biome, each in 2–3 variants and drawn like buildings (outline, three tones,
  shadow):
  - forest: round trees, pines, bushes, flowers, logs, mushrooms, stones;
  - desert: palms, cacti, sandstone rocks, dunes, bones of a big beast (cartoon), a well;
  - snow: snowy pines, ice blocks, a snowman, frozen pond, crystals;
  - lava: basalt pillars, lava pools (animated glow), smoking vents, dead trees, obsidian
    crystals;
  - islands: palms, rocks in the water, a pier, a small boat, reeds.
- `water`: animated foam rings at the edges (`idle`, 12 frames, loop) and a slow shimmer.
- The **same plot ellipse** is under every building in every biome, tinted to the biome's shade
  tone, so the player learns "a plot is a place to capture".

### 5.4 Gameplay overlays and effects

| Asset | Description |
|---|---|
| `troop_badge` | Pill in the owner's colour, white number, 3 px outline; above `fx_anchor` |
| `selection_ring` | Squashed ellipse around the plot, 4 px faction-light stroke with a soft pulse (`idle`, 12 frames) |
| `target_ring` | Like the selection ring, white with dashes, rotating |
| `send_arrow` | A curved, chunky arrow from the source to the target in the faction light colour with an outline; head and tail are separate so the engine can stretch the body |
| `tower_shot` | A glowing bolt (gold for neutral, faction-light otherwise) with a 3-frame trail |
| `impact` | A white puff with 3 stars, 6 frames |
| `capture_burst` | A ring of faction-coloured confetti and stars, 10 frames |
| `level_up` | Gold sparkles and an up arrow, 10 frames |
| `smoke`, `dust` | Soft round puffs, 8 frames each |

### 5.5 Artifacts (powers)

Each artifact has an **icon** (96 × 96, a gold-framed round button) and an **effect**. The
effects are cartoon magic: no fire on people, units only vanish in puffs.

| Artifact | Icon | Effect |
|---|---|---|
| `meteor` | Rock with a flame tail | A falling rock, a shockwave ring, a burnt patch that fades |
| `lightning` | Cloud with a bolt | A small cloud and three zig-zag bolts |
| `frost` | Snowflake | An ice circle; units inside freeze into blue blocks for a moment |
| `haste` | Winged boot | Green speed lines on friendly troops |
| `shield` | Glowing shield | A blue dome over one building |
| `evil_eye` | A big cartoon eye | A purple eye opens over an enemy building and steals a part of its troops |

### 5.6 Interface

- Buttons: rounded rectangles (radius 16), panel fill, a 4 px dark outline and a 6 px darker
  "depth" band underneath; a pressed state without the band.
- Level map: a parchment path through the five biomes with level nodes (locked, open, done with
  0–3 stars), a castle for each world's boss level.
- Stars (empty and full, gold), gem and coin icons, a pause icon, a speed-up icon, the artifact
  bar (a strip of 4–6 slots), win and lose banners (ribbon with the text area left empty for the
  engine).
- Faction portraits: a round helmet emblem per faction for the HUD scores.
- The font is the game's job; the assets leave text areas empty.

## 6. Faction colours in practice

One drawing serves every faction:

- The drawing functions take the faction's `Tones` (`examples/conquest/palette.py`) and its
  sign, so each faction is drawn by the same code with its own colours (blue is the reference
  when designing).
- Each building and unit is exported **once per faction** (5 colour variants, neutral
  included). That is simpler for the engine than tinting at run time, and keeps the outline
  tones right.
- Neutral buildings use thatch on the roofs and a ragged white flag with no sign.

## 7. Building the assets in Character Editor

- One Python script per asset family under `examples/conquest/`, like `examples/puzzles/owl.py`:
  `palette.py` (every colour above, as tuples of light, base, shade and outline), `buildings.py`,
  `units.py`, `terrain.py`, `effects.py`, `ui.py`, and `build_all.py` to write every `.chrproj`
  and export the sheets. Scripts use the editor's API (`EditorApi`: `create_path`,
  `create_ellipse`, `create_skeleton`, `add_bone`, `bind`, `create_animation`, `key_bones`,
  `key_visibility`, `make_switch` / `key_switch`, `create_mesh` / `key_mesh`, `export_sprites`,
  `export_png`).
- Shapes are paths with absolute coordinates on the canvas sizes of section 3, anchors where
  section 3 puts them.
- **Units**: rigid bindings to bones (`bind`); limbs overlap at the joints so rotations leave no
  gaps; walk cycles keyed every 2 frames with clamped interpolation; `close_loop` on loops.
- **Buildings**: one skeleton with a `root` bone (bounce, shake, squash) and a `flag` bone; the
  flag waves with a 3 × 2 mesh keyed with `key_mesh`; smoke and puffs are separate small groups
  animated by bones and opacity keys.
- **Levels** of a building: three groups (`level_1`, `level_2`, `level_3`) in one Switch group,
  so the `upgrade` animation can switch them.
- **Export**: `export_sprites(format="godot")` (or `unity`), `scale` 0.5 for 1× and 1.0 for 2×,
  `padding` 2, one sheet per asset and faction, named `<asset>_<faction>_<level>@<scale>x`.
  Static props and terrain export as PNG (`export_png`) and SVG.
- Known editor limits that matter here: gradients are not animated (glows pulse with opacity
  instead), there is no blur (shadows and glows are flat shapes) and stroke width is constant
  (draw tapering lines as filled shapes).

## 8. Checklist for each asset

1. It follows section 2: 3/4 view, light from the upper left, three tones, own-colour outline,
   one flat shadow.
2. Only colours from section 4.
3. Parts named as in section 5, faction parts drawn in the blue tones.
4. The anchor is in place (section 3).
5. **Readability**: render at 1× on the biome ground. The building type must read in grey
   (desaturated) and the owner from 4× smaller; a unit must read at 32 px tall.
6. It looks like it belongs next to the assets already made (put it in one test scene).
7. The animations loop without a jump; no gore anywhere.
8. Exported in the five faction variants and both scales.

## 9. Order of work

1. `palette.py`, then the **footman** and the **house** (L1–L3), in blue, to fix the style with
   the user before anything else.
2. The forest biome (ground, edge, road, props) and one test level image.
3. The other buildings, cavalry, overlays and effects.
4. The other four biomes, artifacts, the interface.

Ask the user to approve step 1 before going on.

## Sources

Reviews of LandGrabbers read on 2026-12-10 for the mechanics only. They barely describe the look
beyond "bright, cheerful, colourful, no violent scenes", and no art was taken from them:
[JayIsGames](https://jayisgames.com/review/landgrabbers.php),
[148Apps](https://www.148apps.com/reviews/landgrabbers-review/),
[Medievalists.net](https://www.medievalists.net/2011/08/26/landgrabbers-medieval-conquest-strategy-for-the-ipad/),
[Big Fish Games](https://bigfishgames.com/us/en/games/6253/landgrabbers).

## 10. Made so far

- 2026-12-10, step 1 (awaiting the user's approval): `examples/conquest/palette.py`,
  `footman.py` (rig, `walk`, `cheer`), `house.py` (levels 1–3 in a switch group, `produce`),
  `build_preview.py` (projects for every faction and the previews in `examples/conquest/out/`,
  including `scene-1x.png` and `scene-grey.png` for the readability check). The gold faction
  became orange: gold roofs could not be told from neutral thatch.
