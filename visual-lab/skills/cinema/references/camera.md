# Visual Lab 4.3 camera clock

Follow Director's current interview. Each important shot needs a viewer question, visible cue, likely misunderstanding, stable reference, selected treatment, timing and fallback. Keep any user-specified anchors and restrictions. Use the Cinematographer catalogue to translate each approved move into numerical keys. A move name or a text answer alone cannot drive a camera.

## One timeline, two supported layouts

The format below illustrates the timing and pose fields of an existing plan. Keep the shot's evidence, provenance, anchors, alternatives and operator decisions supplied by Director.

```json
{
  "fps":24,"format":"9:16","seconds":4,
  "shots":[
    {
      "id":"approach","seconds":2,"visual":"Reveal the mark before contact",
      "camera_plan":{
        "interval_frames":[0,48],"transition_in":"cut",
        "camera":[
          {"p":0,"target":[0,0,0.3],"span":1.5,"yaw":0,"pitch":0,"fov":38},
          {"p":0.8,"target":[0,0,0.3],"span":0.9,"yaw":0,"pitch":0,"fov":38},
          {"p":1,"target":[0,0,0.3],"span":0.9,"yaw":0,"pitch":0,"fov":38}
        ]
      }
    },
    {
      "id":"contact","seconds":2,"visual":"Compare the edge to the fixed mark",
      "camera_plan":{
        "interval_frames":[48,96],"transition_in":"continue","event_frame":72,
        "camera":[
          {"p":0,"target":[0,0,0.3],"span":0.9,"yaw":0,"pitch":0,"fov":38},
          {"p":1,"target":[0,0,0.3],"span":0.9,"yaw":0,"pitch":0,"fov":38}
        ]
      }
    }
  ]
}
```

- **Local tracks.** Put keys in each shot's `camera_plan.camera`. Index frames from zero. The first frame belongs to the shot, the end is exclusive. Compute boundaries by rounding cumulative seconds times fps to the nearest integer, ties to even. This matches `timing.py`. Each shot spans at least one frame. Local progress is `i / max(1,N-1)` within that shot. A single-frame still uses the first pose. Check the planned image region, reading order and scale separately for each still.
- **Hard cuts.** Use `transition_in: "cut"` (default). The last shot ends on its own final key. A cut starts a separate curve from the incoming first key. During fractional scrubbing the outgoing pose holds until the exact cut.
- **Continuous joins.** Use `"continue"` to require compatible world poses, lens, focus and one-sided velocities. The compiler compares world position and target scaled to frame height, the up vector, vertical FOV in radians, log span, log focus and log(1 + aperture). The pose tolerance is 0.00001 in this combined norm. A sampled velocity difference above 0.035 per frame is rejected, with up to 0.10 additional allowance for visible easing to rest. A numeric pass still requires looking at the join and checking occlusion, lighting, focus and meaning. For uninterrupted nonzero speed through a boundary prefer a single shared track.
- **Legacy shared track.** A top-level `camera` array uses global progress across the whole plan. The legacy `compile` sampler works with just this array and optional spaces. Exporting frames also requires duration, fps and aspect ratio. Do not mix local and shared keys. Keep the shared path for a true continuous take. Use local tracks for independently edited cuts.

## Geometry and optics

Coordinates are metres, Z up. At zero yaw and pitch the camera faces +Y. Use unwrapped degrees such as 350 → 370. The local progress `p` increases strictly from 0 to 1 with both ends present. Target is a world XYZ point. Span is the vertical extent at that target. FOV is **vertical**, in degrees, above 0 and below 179. Pitch accepts −90 to +90 inclusive. Yaw defines screen orientation at either pole. The sampler uses monotone cubic interpolation, log scale for span and zero endpoint tangents.

- With no explicit `position`, moving closer at constant FOV produces a real dolly. Distance is `span / (2 * tan(fov/2))` with the angle converted to radians. A change of viewing angle around a fixed target gives an orbit.
- For an optical zoom keep the same explicit `position` at every key and change FOV. Explicit-eye mode requires position on every key. It computes distance, view direction and visible span from the actual eye, target and lens. Supply coherent span, yaw and pitch at the keys. Varying target with a fixed eye turns the camera. Never replace a requested perspective move with a crop.
- `roll` is rotation about camera-local +Z in degrees. The returned orthonormal `up` already includes it. Do not apply it twice.
- `focus` is independent focal distance in metres. By default it follows target distance. `aperture` is a positive f-number or 0 for disabled depth of field. Specify both on every key of a focus pull. Check that the selected renderer actually applies changes to focus. Label any unavailable effect.
- Unsupported key fields and invalid magnitudes raise errors. Store descriptive metadata on the shot, outside the keys. Stabilize the reference during a measurement. A moving or defocused reference can invalidate the explanation.

## Execution

Run `node scripts/export.js PLAN.json NEW.json` in the Cinema skill. It accepts a timed plan or a resolved Director state and writes a new file without overwriting existing output. The exported `source_sha256` hashes the exact input bytes. Compare it to the plan before applying the path. Frames contain `i`, `shot`, global `p`, `localP`, `position`, `target`, `up`, `distance`, `focus`, `aperture`, `span`, `fov`, `yaw`, `pitch`, `roll` and `space`. Use Blender local −Z as the viewing direction and local +Y as the returned up direction. Set vertical sensor fit, the vertical field of view and any active depth of field. Keep interpolation from bridging a cut. Recheck near and far clipping at each scale. A trajectory file proves only that poses were computed. Inspect the rendered artifact.

For one pose run `node scripts/camera.js PLAN.json 0.55`. The unbundled JS module exposes `VLCamera` in a browser and the same API via Node require. Call `VLCamera.compileFrames(plan)` once and use the returned sampler with integer frame indices. It exposes `.count` and `.intervals`. For scroll use `VLCamera.compile(plan)` and sample normalized global progress. Use `i / max(1,count-1)` for the same pose as the film. Sampling has no hidden playback state. Preserve the user's orbit until they request return or replay. Test reverse travel through the transition and reduced-motion views.

## Different worlds

For a single world omit spaces. A global `spaces` array uses global progress. For local tracks with independent worlds place `spaces` in the corresponding `camera_plan` instead. Use only one convention in a timeline.

```json
[
  {"p":0,"id":"object","origin":[0,0,0],"unitsPerMeter":1},
  {"p":0.55,"id":"detail","origin":[0,0,0.12],"unitsPerMeter":1000}
]
```

Convert geometry by `(world − origin) * unitsPerMeter`. The sampler has already applied this transformation to the camera. Each world needs real geometry with consistent axes and scale. The calling renderer must switch the corresponding scene or report that this path cannot be rendered. Render both sides of a change and compare the landmark, tangent, light and silhouette. A cross-scale match must not suggest a physical route where none exists. Use separate labelled views when continuity would mislead. Verify the event before, during and after, then play the transition at normal speed and without sound where appropriate.
