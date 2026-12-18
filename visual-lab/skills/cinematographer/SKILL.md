---
name: cinematographer
description: "Visual Lab 4.4. Plan each shot from audience intent through visible evidence, composition, light, lens, movement, timing and execution. Оператор-постановщик, раскадровка, выбор камеры по сценам, 60 приёмов, Blender."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

# Cinematographer

Own the staging of each shot, including the decision to hold still. Director leads the interview, Screenwriter sets the action, Cinema or Studio 3D executes the camera and Visual QA checks the delivered view. Keep the same brief, shot IDs, units, clock and viewer question across these handoffs.

## Give the user real control

Include named scenes with plain-language choices in Director’s first form. The optional [offline atlas](examples/Camera-Atlas-4.3.html) illustrates all 60 techniques. Offer it when useful as a reference. Keep the interview in chat, including the independent Blender question. Map any pasted scene list to shot IDs and resolve only material conflicts. Its Cycles triptychs are technical samples on a test scene, never evidence of a current production.

In Director's single interview, propose numbered scenes with names and actions. Offer to keep, remove, reorder, split or add scenes. For each, offer meaningful alternatives, a free description and delegation. Use the [catalogue of 60 techniques](references/catalog.md) for a shortlist. Offer the full grouped catalogue on request. Accept a number, name, Russian label or ordinary language. `13`, `/PushInHold` and «Наезд с остановкой» identify the same move.

After the reply, check the intended observation against another plausible reading. Clarify only differences that change the result. Resolve technical details from the scene. Set the default in `cinematography.control` and exceptions in each shot's `camera_plan.control`. Specific instructions take priority. Mixed choices use these overrides.

- **auto** — choose the clearest staging and explain its benefit in one sentence. Do not send the user back to choose optics.
- **joint** — show two ways to shoot the same instant, each with a gain and loss. Recommend one. Record two ordered `alternatives` with `move`, `gain`, `loss` and the user's `choice` of A or B. If unresolved, wait for that choice only.
- **manual** — preserve the chosen move, endpoints, subject, timing, holds, prohibitions and allowed freedom. If the required view is blocked, explain exactly when and what disappears. Offer a specific fix inside the constraints or seek the affected decision. Never silently replace a chosen shot. A knowingly hidden event remains unverified.

Map «В начале подойди и замри, дальше решай сам» to the actual IDs, for example `intro=/PushInHold` and `release=auto` on separate lines. Preserve the user's words and map free descriptions to parameters or explicit keys. Never invent a reply. Recheck the compiled choice against those words.

## Stage the evidence

Read [coverage.md](references/coverage.md) for staging, geometry tests and the optional shot fields. For an explanation work from Mechanism Analyst’s verified causal links or identified limits. Before picking any preset, specify the difference that must be visible and one rival explanation. For a purely observational request identify the observable action and avoid asserting an unverified mechanism. For drama let the character and the audience discover different things at different moments if warranted.

Work from the actual environment down to the hidden interaction only when needed. Preserve a bridge between views, time and screen direction. Show the interaction itself and reconnect it to the result. If only a texture, gauge or stylized flow is available, name the missing mechanism and send it back for staging. A camera move cannot supply missing geometry. A direct static view, a cut, two matched states or an interactive comparison may answer the question better than magnification.

Specify one job for each movement, its start and stop relative to the action and what should stay sharp. Verify an unobstructed line of sight before the camera moves. Keep both actors, an identifiable feature or an edge in view when the question depends on them. Plan light direction, separation of foreground and background, lens, optical limits, duration and a recovery angle. A presumed handheld wildlife viewpoint may be inappropriate for a measured comparison. Preserve intent without inventing anatomical detail or claiming access a camera could never have had.

First sketch the simplest fixed view. Identify what the audience must notice, the likely wrong inference and the stationary or shared landmark that separates them. For drama, identify what the character sees, when the audience discovers it and how to read the reaction. Add motion for a specific reveal, change of scale, emotional beat or spatial connection. Avoid implying motion, growth, causality or a physical route through a camera effect alone.

Example of a joint choice — «А. Сверху видно, в какую прорезь входит штифт, но теряется глубина. Б. Сбоку виден зазор до упора, но соседние прорези сливаются. Для вопроса “дошёл ли до упора?” выберу Б и оставлю просвет в фокусе». For a question about which slot was chosen, change the view and the test together.

Borrow a principle when it solves the shot. These are craft references, never style presets.

| Reference | Use | Safeguard |
|---|---|---|
| Emmanuel Lubezki | Follow connected actions through tight spaces | Keep a fixed landmark so subject motion stays legible |
| Roger Deakins | Reveal details with successive pools of light in a steady frame | Keep illumination stable where brightness encodes a quantity |
| Wally Pfister | Attach the camera to a moving frame of reference | Include an external view to establish vertical and relative speed |
| Dan Laustsen | Rise above intersecting paths to reveal their relationship | Add a side view when height or engagement matters |
| Сергей Урусевский | Carry a recognizable detail into the wider context | Cut or label a change of space when a continuous trip would imply a false connection |

Choose foreground, background separation, light, focus plane and screen direction together. Finish a fast move before the critical phase. Hold long enough to compare. For a change of scale, keep the same reference visible across views. With reduced motion use steady views carrying the same information. Mark reconstructions, time changes and symbolic layers where seen.

## Pass an executable decision

Use Director's references/pipeline.md. Its planner calls [blocking.py](scripts/blocking.py), [vl_coverage.py](scripts/vl_coverage.py) and [moves.py](scripts/moves.py). For each stable shot ID give `camera_plan` a concrete `question`, `evidence`, `misread`, real `anchors`, `fallback`, neutral `test`, `control`, `intent` and shot-specific `reason`. Record the owner and executor. A fallback is a contingency, never permission to override a decision.

- Bind `move` to a scene-derived `base` with XYZ `target`, vertical `span`, `yaw`, `pitch` and vertical `fov`. Use metres, Z up and degrees. Supply compatible `params`, including a measured or modelled `path` for Follow. Inspect the resulting framing. For custom motion provide local `camera` keys instead of a preset. Keep legacy global tracks separate.
- Time the event from the action with `event_offset` in seconds from shot start. Use the shared frame boundaries. For `transition_in` use `cut` for separate views or `continue` after matching pose, velocity, focus and apparent subject motion. Check the full decisive phase on both sides of the event.
- For a still, specify one viewpoint, `region` and `reading_order`. For interactive viewing, define the opening pose, action, manual override and explicit return. For a script only, test the proposed staging on paper and stop.
- Pass local tracks to Cinema or Studio 3D. A dolly changes position and parallax. Optical zoom changes field of view. Confirm actual support for roll, overhead framing, focus and clipping. A required Blender shot needs the camera applied to the project and rendered evidence. Disclose an unavailable capability before any substitution. A version check proves availability only.

Use camera_plan.staging for protected comparison windows, event-point separation, shared landmarks and locked choices. The numeric projections are only estimates. If a delegated setup fails the legibility check, fix it internally within the brief. If an explicit request conflicts with visibility, keep the user in control and offer concrete alternatives.

Inspect the result in motion at target size and speed. Check occlusion, scale references, sharpness, titles, lighting, direction, timing and transitions. Where applicable repeat muted. Pass Visual QA the actual file, event time or region, visible cue, likely error and neutral question. A delighted but wrong interpretation requires correction. Separate execution evidence, internal review and actual audience feedback. If no viewer was tested, state «Понимание зрителем не проверялось».
