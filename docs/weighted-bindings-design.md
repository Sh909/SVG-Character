# Weighted bindings design (Synfig feature 5)

Status: **approved and implemented, 2026-11-06.** Automatic weights only, as the user
chose: per-node manual weights can come later if these fall short. Background: "Synfig
review" in `docs/decisions.md`.

## Goal

Today a part follows one bone rigidly, so a character needs separate pieces that
overlap at the joints. With a weighted binding one continuous shape, such as a whole
arm, a tail or a cape, bends smoothly across several bones.

## How Synfig does it

Reference only, nothing is copied.

- **Blend per point** (`valuenode_boneinfluence.cpp`): each vertex is multiplied by a
  weighted sum of bone matrices. Its tangents go through the same matrix.
- **Automatic weights** (`bone.cpp`): each bone has a capsule (width at the origin
  and at the tip). The weight falls with the distance to it, through `sin(x·π/2)`.
- **Mesh layer** (`layer_skeletondeformation.cpp`): deforms the rendered image through
  a grid. Out of scope: it distorts pixels and loses the vector result.

## The approach

**Linear blend skinning of the outline, at display time.** For a point `p` at rest:

```
p' = Σ wᵢ(p) · Δᵢ(p)        Δᵢ = bone i posed world @ inverse(bone i rest world)
```

These are the deltas rigid bindings already use, so poses, animation keys and
interpolation need no change.

### Art stays untouched

As with rigid bindings, the stored art is never posed. `Display` gains:

```python
deformed: Mapping[str, PathData]  # element id -> shown outline, in its LOCAL coordinates
```

Using local coordinates is what keeps this small. Transform, stroke, opacity,
animated colours and z-order all keep working, and only the outline is replaced:

| Place | Change |
|---|---|
| `render/painter.py`, canvas items | Draw `display.deformed[id]` instead of `element_path` |
| `render/geometry.py` | Hit testing and bounding boxes use the deformed outline |
| `core/svg/exporter.py` | Writes `<path d=...>` for a deformed element |
| `export/sprites.py` | Nothing: it renders through `Display` |
| Selector, node tool | Nothing: they edit at rest, as today |

### Why subdivide

A rectangle has four nodes. Even one cubic bends somewhat, since its two handles follow
their own bones, but it cannot follow a shape over several joints. So at display time each
segment is split into short cubics (De Casteljau) and the pieces are deformed. Nodes never
need to be added by hand, and any element works (shapes and text through `outline()`), with
no convert-to-path step. The cost is extra nodes in a posed SVG export.

### Automatic weights

Weights come from the distance from `p` at rest to each bone's segment at rest:

```
wᵢ = 1 / max(dᵢ, ε)^FALLOFF         normalized, keeping the 4 largest
```

They are computed from rest geometry, not stored. So **editing the art or moving a
bone at rest can never leave weights stale**. They are cached per element until the
outline or the bones change.

### Data model

`Binding` already has a `kind` field, reserved for this:

```python
@dataclass(frozen=True, slots=True)
class Binding:
    node_id: str
    bone_id: str  # rigid: the bone. smooth: the bone it was bound to
    kind: str = RIGID  # RIGID or SMOOTH
    bones: tuple[str, ...] = ()  # smooth: the influencing bones (empty: all of the skeleton)
```

The fields are additive, with defaults, so old files load and `FORMAT_VERSION` stays 2.
Binding a group binds it as one: each element inside deforms, as with rigid bindings.

## User interface and AI tools

- **Skeleton ▸ Bind Smooth to Skeleton** (Ctrl+Alt+P; Ctrl+Shift+P is Preferences). Unbind and the Bones panel keep
  working; the panel marks smooth pieces.
- **AI:** `bind_smooth(refs, bones?)`; `get_node` and `get_summary` report the kind.

## Known limitations

- **Linear blend skinning** loses volume at sharp bends ("candy wrapper"). Accepted:
  it is the industry default. Seen in the app: fine at 85 degrees, pinched and folded at
  150.
- **Gradients** stay in the element's coordinates and do not bend. **Clips and masks**
  of a deformed element do not bend either.
- **Stroke width** stays constant. Fine for game outlines.
- **Rigid and smooth mix freely** per object.
- **No IK, no Spine or Godot skeleton export.** Sprite sheets show the deformation
  because they are rendered.

## Performance

Python per frame, so a budget was set: 30 ms. Weights and subdivision are cached
(`rest_skin`), leaving only the blend. Measured with 50 shapes on 12 bones: the first frame
takes 123 ms to fill the cache, then bending takes 15 ms a frame (22 at worst) and drawing 6.

## Steps (app starts and tests pass after each)

1. `core/skeleton/skinning.py`: weights, subdivision, blend (pure, no Qt).
2. `Binding` fields, `bind_smooth` command, `Display.deformed`.
3. Painter, canvas items, hit testing, bounding boxes.
4. SVG export; sprites verified.
5. Menu, shortcut, Bones panel, AI tool.
6. Performance check, visual check on a real window, docs.
