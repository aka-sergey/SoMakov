---
name: motion-lab
description: "Visual Lab. Движения человека, посадка, контакт с предметами, физика и окружение. Use for character posing, seat fitting, rigid body contacts, gravity, fluid or environmental motion in 3D."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

Identify the frame of reference, body or field being followed, driver and constraint. Compare motion relative to a stable reference before, during and after the change. Use a second view if the motion is along the sight line. A keyed collision or trajectory shows the authored path. A force, acceleration or causal claim needs its own support. Document the assumptions and limits of any custom solver.

# Motion and contact

Use the existing conversation. Refer a missing private measurement to Director only if it changes the requested accuracy. No configurator. Prefer existing assets, project units, named anchors and approved camera. For contact, show the target and both surfaces in one shot if feasible. Cache a sampled motion once for both formats. No external generation by default.

## Built-in paths

Stage `scripts/motion.py` in scratch. Use fresh output names. Run from this skill directory or adjust the script path. Units are metres and seconds, Z up, +X forward. JSON runs in Python 3.9+ without Blender.

- `python3 scripts/motion.py sit poses.json --height .46 --width .46 --depth .42 --seconds 3 --fps 24 --rise` solves seated contact and return. Omit --rise to end seated. Use actual measurements when known. A generic chair and articulated clothed mannequin are demonstration stand-ins. Height .36–.56, width .38–.85, depth .38–.54. Some combinations fail reach or overlap checks. Respect these failures.
- `python3 scripts/motion.py drop fall.json --radius .09 --start 1.5 --gravity 9.81 --restitution .64` calculates a sphere against a level plane with continuous impact times, constant gravity and no drag. Start is centre height. The free-flight model terminates rebounds below .01 m/s. Do not infer a material coefficient from appearance.
- Only when Blender is selected, replace the Python invocation for either path with `blender -b --factory-startup --disable-autoexec --python-exit-code 3 --python scripts/motion.py -- sit pose.blend --rise` and adjust options. Use .blend or animated .glb with Blender 5.x. The script resets its own background scene. Never run inside an open project. Reopen, inspect early, contact and final frames, check dimensions and camera fit. Apply the authored camera through studio-3d for the requested views. A built-in reference camera can only verify poses. Render the planned frames and use the editor for MP4. Preserve exported glTF axes when importing.

The stylized sit path uses paired two-link sagittal IK with fixed feet, a prescribed trunk arc, arm posing and sampled link clearance checks. JSON joint pairs are [x,z]. The Blender hands also move laterally. Verify the pelvis bottom at the seat, planted soles, knees and backrest independently. This is a geometric proxy with keyed rigid pieces, no skinning, full mesh collision, load or balance prediction. For supplied characters fit contact anchors to their proportions, solve IK with knee poles, check elbows, hands, props and fabric in world space, then bake. Require an actual rig, mesh and motion check before claiming a realistic result.

## Other physical scenes

Use real units, source fields and an explicit timebase. For rigid simulation configure scale, mass, collision shape, passive floor and time steps. Compare a coarse bake with a finer one for tunneling and drift. For fluids establish domain bounds, source, obstacles, gravity, viscosity, scale and boundary conditions. Reuse an existing cache or test low resolution before baking the requested range. Without verified inputs label particles, flow lines, smoke or thermal maps as illustrations. Never present these as engineering validation.

Keep horizon, gravity, shadows and reflection directions consistent across cuts. Use a simple ground and area lights for contact checks. Add fog, wind, weather, vegetation and background detail only if they explain the scene. Cache environment and motion separately.
