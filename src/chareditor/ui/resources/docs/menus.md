# Menus

Every entry of every menu. Panels that a menu opens have a page of their own.

## File

| Entry | Shortcut | What it does |
|---|---|---|
| New | `Ctrl+N` | Starts an empty project. |
| Open… | `Ctrl+O` | Opens a `.chrproj` project, or an `.svg` as a new unsaved document. |
| Save | `Ctrl+S` | Saves the project. |
| Save As… | `Ctrl+Shift+S` | Saves the project under another name. |
| Import… | `Ctrl+I` | Adds an SVG to this document, with one group per SVG layer. See [SVG Files](guide-svg.md). |
| Export… | `Ctrl+Shift+E` | Opens the [Export](panel-export.md) panel on its Image tab. |
| Export Animation… | `Ctrl+Shift+X` | Opens the Export panel on its Animation tab. |
| Document Properties… | `Ctrl+Shift+D` | Opens [Document Properties](panel-document.md). |
| Quit | `Ctrl+Q` | Closes the app, asking first about unsaved changes. |

## Edit

| Entry | Shortcut | What it does |
|---|---|---|
| Undo | `Ctrl+Z` | Undoes the last step. |
| Redo | `Ctrl+Shift+Z` | Redoes it (`Ctrl+Y` also works). |
| Cut | `Ctrl+X` | Copies the selection and deletes it. |
| Copy | `Ctrl+C` | Copies the selection. |
| Paste | `Ctrl+V` | Pastes, a little away from the original. |
| Paste In Place | `Ctrl+Alt+V` | Pastes where the original was. |
| Duplicate | `Ctrl+D` | Copies the selection right above itself. |
| Delete | `Del` | Deletes the selection (`Backspace` also works). |
| Select All | `Ctrl+A` | Selects every object that is neither hidden nor locked, in all layers. |
| Deselect | | Selects nothing (`Esc` with the Selector). |
| Resize Page to Selection | `Ctrl+Shift+R` | Fits the page to the selection, or to the drawing if nothing is selected. |
| Preferences… | `Ctrl+Shift+P` | Opens [Preferences](panel-preferences.md). |
| Allow AI Connection | | Lets an AI edit the open document. See [AI and Command Line](ai-and-cli.md). |

## View

| Entry | Shortcut | What it does |
|---|---|---|
| Zoom ▸ Zoom In | `+` | Zooms in. |
| Zoom ▸ Zoom Out | `-` | Zooms out. |
| Zoom ▸ Zoom 1:1 | `1` | One document unit is one screen pixel. |
| Zoom ▸ Zoom Selection | `3` | Fits the selection in the view. |
| Zoom ▸ Zoom Drawing | `4` | Fits all the art in the view. |
| Zoom ▸ Zoom Page | `5` | Fits the page in the view. |
| Zoom ▸ Center Page | `Ctrl+4` | Centers the page without zooming. |
| Show/Hide ▸ Commands Bar | | Shows or hides the bar of commands. |
| Show/Hide ▸ Tool Controls Bar | | Shows or hides the options of the tool. |
| Show/Hide ▸ Toolbox | | Shows or hides the tools. |
| Show/Hide ▸ Rulers | `Ctrl+R` | Shows or hides the rulers. |
| Show/Hide ▸ Palette | | Shows or hides the colours. |
| Show/Hide ▸ Statusbar | | Shows or hides the status bar. |
| Page Grid | `#` | Shows or hides the grid. |
| Snapping ▸ Enable Snapping | `%` | Turns [snapping](interface.md) on and off. |
| Snapping ▸ Grid | | Snap to the grid, while it shows. |
| Snapping ▸ Nodes | | Snap to path nodes. |
| Snapping ▸ Object Edges | | Snap to outlines. |
| Snapping ▸ Bounding Boxes | | Snap to corners, midpoints and centers of boxes. |
| Snapping ▸ Page | | Snap to the page. |

## Layer

| Entry | Shortcut | What it does |
|---|---|---|
| Layers and Objects… | `Ctrl+Shift+L` | Opens [Layers and Objects](panel-layers.md). |
| Add Layer | `Ctrl+Shift+N` | Adds a layer. |
| Rename Layer… | | Renames the current layer. |
| Duplicate Current Layer | | Copies the current layer with what is in it. |

## Object

| Entry | Shortcut | What it does |
|---|---|---|
| Layers and Objects… | `Ctrl+Shift+L` | Opens that panel. |
| Fill and Stroke… | `Ctrl+Shift+F` | Opens [Fill and Stroke](panel-fill-stroke.md). |
| Text and Font… | `Ctrl+Shift+T` | Opens [Text and Font](panel-text.md). |
| Transform… | `Ctrl+Shift+M` | Opens [Transform](panel-transform.md). |
| Align and Distribute… | `Ctrl+Shift+A` | Opens [Align and Distribute](panel-align.md). |
| Group | `Ctrl+G` | Puts the selected objects in a group. |
| Ungroup | `Ctrl+Shift+G` | Dissolves the selected groups (`Ctrl+U` also works). |
| Switch Group | | Makes a group show one child at a time. See [Sprite Swaps](guide-swaps.md). |
| Next Switch Child | `Alt+.` | Shows the next child. |
| Previous Switch Child | `Alt+,` | Shows the previous child. |
| Clip ▸ Set Clip | | Shows only what is inside the top object. See [Clip and Mask](guide-clip-mask.md). |
| Clip ▸ Release Clip | | Puts the clip back in the drawing. |
| Mask ▸ Set Mask | | Uses the top object's brightness as opacity. |
| Mask ▸ Release Mask | | Puts the mask back in the drawing. |
| Raise to Top | `Home` | Moves the selection above everything in its layer. |
| Raise | `PgUp` | Moves it one step up. |
| Lower | `PgDown` | Moves it one step down. |
| Lower to Bottom | `End` | Moves it below everything in its layer. |
| Rotate 90° CW | `Ctrl+]` | Turns it clockwise. |
| Rotate 90° CCW | `Ctrl+[` | Turns it counterclockwise. |
| Flip Horizontal | `H` | Mirrors it left to right. |
| Flip Vertical | `V` | Mirrors it top to bottom. |

## Path

All of these are explained in [Paths and Booleans](guide-paths.md).

| Entry | Shortcut | What it does |
|---|---|---|
| Object to Path | `Ctrl+Shift+C` | Turns shapes and texts into editable paths. |
| Stroke to Path | `Ctrl+Alt+C` | Turns a stroke into a filled shape. |
| Union | `Ctrl++` | Joins the objects into one. |
| Difference | `Ctrl+-` | Cuts the top object out of the one below. |
| Intersection | `Ctrl+*` | Keeps what they share. |
| Exclusion | `Ctrl+^` | Keeps what they do not share. |
| Division | `Ctrl+/` | Cuts the objects below into filled pieces along the top one. |
| Cut Path | `Ctrl+Alt+/` | Splits their outlines along the top one. |
| Combine | `Ctrl+K` | Joins objects into one path. |
| Break Apart | `Ctrl+Shift+K` | Puts every subpath in its own path. |
| Simplify | `Ctrl+L` | Removes nodes, keeping sharp corners. |
| Reverse | | Flips the direction of the path. |

## Text

| Entry | Shortcut | What it does |
|---|---|---|
| Text and Font… | `Ctrl+Shift+T` | Opens [Text and Font](panel-text.md). |

## Skeleton

| Entry | Shortcut | What it does |
|---|---|---|
| Pose Mode | `Ctrl+Tab` | Goes between editing and posing. |
| Show Bones | `Ctrl+Shift+H` | Shows or hides the bones. |
| Bind to Bone | `Ctrl+P` | Makes the selected objects follow the selected bone. See [Skeletons and Binding](guide-skeleton.md). |
| Bind Smooth to Skeleton | `Ctrl+Alt+P` | Makes the skeleton's bones bend one shape. |
| Unbind from Bone | | Releases the selected objects. |
| Reset to Bind Pose | | Puts the bones back at rest. |
| Bones… | `Ctrl+Shift+J` | Opens the [Bones](panel-bones.md) panel. |

## Animation

| Entry | Shortcut | What it does |
|---|---|---|
| Play / Pause | `Space` | Plays or pauses the animation. Holding it and dragging on the canvas pans instead. |
| Previous Frame | `Ctrl+Left` | Goes one frame back. |
| Next Frame | `Ctrl+Right` | Goes one frame on. |
| Insert Key | `K` | Keys the selected bone and those changed. |
| Auto-Key | | Keys every pose as you make it. |
| Add Keyframe | | Marks this frame as a keyframe. See [Animation](guide-animation.md). |
| Previous Keyframe | `Left` | Goes to the keyframe before. See [The Interface](interface.md) for when a tool has the arrows. |
| Next Keyframe | `Right` | Goes to the keyframe after. |
| Lock Past Keyframe | | Keeps what the keyframe before shows when keying after it. |
| Lock Future Keyframe | | Keeps what the keyframe after shows when keying before it. |
| Generate Motion… | | Keys a wave, float, pulse or sway. See [Generating Motion](guide-motion.md). |
| Import Lip-sync… | | Keys a mouth from a Papagayo or Rhubarb file. See [Sprite Swaps](guide-swaps.md). |
| Timeline… | `Ctrl+Alt+T` | Opens the [Timeline](panel-timeline.md). |

## Help

| Entry | Shortcut | What it does |
|---|---|---|
| Documentation | | Opens this window. |
| About | | Says what the program is. |
