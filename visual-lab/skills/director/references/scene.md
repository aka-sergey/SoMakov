# Shared model, camera and viewer

Use this route for illustrative rectangular solids with flat materials. It uses a software depth buffer. For shaped objects, photorealistic lighting, multiple spaces, optical blur or a requested Blender production use the appropriate specialist renderer.

Stage director/scripts/{deliver.js,scene.js,audience.html} together. Keep cinema/scripts/camera.js in the sibling skill when using a camera path. Use Node 18+ in project scratch. Use fresh output filenames.

1. Prepare scene.json with metric Z-up coordinates, title, note, units "m" and 1–4000 parts in dependency order. Each part uses unique string id, label, group, centre pos, positive size, #rrggbb color, displacement offset, and an after array of earlier IDs. Triples follow X,Y,Z. Avoid private identifiers and production notes in audience fields.
2. Use the final timeline from Director and Screenwriter as plan.json. A standalone HTML without shots can still use {"seconds":8}. Add ordered events for explicit motion. Omission animates an empty-to-complete assembly. For camera comparisons where the model stays fixed provide events [{"p":0},{"p":1}].
3. Use the full compiled per-shot camera plans for perspective projection. Each shot needs an id, seconds and camera_plan.camera. The viewer draws the first frame initially. Global camera-only plans retain their former orthographic framing unless "projection":"perspective" is explicit. With no per-shot track the viewer opens on the final state. Do not mix local and global tracks.
4. A perspective shot uses camera position, target, rolled up vector, and vertical field of view. Span names the vertical field at the target. Preserve the format and check both the movie aspect and the viewport of the actual viewer. The browser adapts horizontal coverage as it resizes. A narrower viewport can crop important objects. Aperture-based blur and multiple spaces are unsupported and raise an error. For orthographic legacy views span fits the short side. An orthographic scale change cannot show perspective parallax.

Example clock for section and return, without a camera track.

```json
{"seconds":6,"format":"16:9","fps":24,"events":[{"p":0},{"p":0.4,"cut":0.46},{"p":0.65,"cut":0.46},{"p":1}]}
```

p runs from 0 to 1 strictly. Each key sets built (fraction of the ordered list, default 1), cut (remove from minimum Y, default 0) and explode (multiply offset, default 0). All values are normalized. Set linear true on the start of a segment for constant speed. A partially added part travels from its display offset. These paths illustrate order and require separate clearance checks.

```sh
node director/scripts/deliver.js scene.json plan.json view.html
node director/scripts/deliver.js scene.json plan.json picture.mp4 1280
python3 cinema/scripts/finish.py plan.json picture.mp4 film.mp4
```

Choose requested outputs only. Movie rendering requires FFmpeg with libx264. Width must be even. Use format 16:9, 9:16 or 1:1, integer fps 1–120 and a positive duration up to 600 s. Use a short low-resolution check before long exports. The optional last pass applies prepared overlays, grade and sound to a silent master. It does not typeset shot text. Localize Russian viewer strings in staged copies as needed. HTML embeds only the audience controls, clock, model and captions. It has no soundtrack.

For an anchor test inspect engine.visibility(image,width,partIds) on the result of engine.frame(width,height,frameIndex/Math.max(1,frames-1)). Each entry contains name, visible pixels and [left,top,rightExclusive,bottomExclusive] after occlusion. Zero pixels gives null bounds. Check before, during and after critical events, including the whole interval at risk. Pixel counts only verify visibility. Inspect the final file to judge clarity, labels, contrast and speed separately.

The viewer locks the manual camera after drag, wheel or arrow keys. The slider, shot jumps and replay keep that view until explicit return. For local shots “К сценарию” restores the authored view at the same frame. For legacy plans “Сброс” returns to the final view. Reduced motion advances in steps. Test offline playback, backward seeking, orbit, section, explode when available, picking, zoom, keyboard, reset and replay. Report real browser checks separately from a DOM simulation. Check the movie independently for timing, cropping, captions and sound.
