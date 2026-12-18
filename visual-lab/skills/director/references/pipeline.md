# Visual Lab 4.4 · From conversation to visible evidence

Read [interview.md](interview.md) first. For every new visual assignment or independent revision give the single comprehensive interview before project work. Ask about Blender separately, even for delegated camera choices. Include a short list of named scenes, appropriate ways of filming each in plain language and what changes if a scene is omitted. Permit omission, addition, reordering, free descriptions, individual locks and delegation. Never load a scene or run a tool to generate that first form. Wait for a current human answer. A stop takes effect immediately.

## One current record

Director keeps the UTF-8 JSON privately. In `intake` use a fresh `request_id`. Record `asked_for` for the displayed interview and `answered_for` only for an actual reply to it. Store the relevant reply in `response`, then normalize `answers` with these keys. Preserve the user's words separately from your recommendations.

```text
purpose audience scope output look camera action sources labels audio limits success
```

Record the separate `intake.blender` as yes, no or auto. Omission, silence, old answers and a default button cannot supply a decision. A general camera delegation alone never decides the tool or authorizes spending. Describe the real consequence of using Blender on this task. A yes requires project work through Blender before delivery, no excludes even probing it, auto calls for a reason and a decision. Set auto_blender true or native blender only when selected. Keep expenses local and external spending zero unless expressly authorized. Stop at a written plan when that is all the user requested.

The assistant checks the origin and meaning of the reply in chat. The script can check ID continuity and reject empty fields and placeholders, but cannot authenticate arbitrary text or reason about an unseen scene. Never invent filler. Normalize an explicit delegation to concrete proposed decisions and label who made them. Re-evaluate the strongest competing interpretation on each reply. Put consequential unresolved questions in `critical_gaps`, even if all fields are filled. Preserve the record and decisions through clarifications. Evidence from a document, artistic discretion, and user constraints have different owners. For an unknown cause set `cause_status` to unknown, keep `claims_cause` false and show the observation only. If a hypothetical model is appropriate use illustrative with the actual on-screen `model_label`. Verify that label in the final artifact.

Run the following examples from the skills directory in a staged package. Use fresh output names throughout. For a first answer omit the optional previous state. For clarifications pass the last clarify state and merge new information into the same record. For a new edit pass the previous completed state to compute reuse. Internal refinements to a resolved record keep its ID and omit the previous completed state for that same request.

```sh
python3 director/scripts/direct.py BRIEF.json STATE.json --previous PRIOR.json
```

- **ask** means no current answer or stale interview. Show the complete form. The machine-readable scene_menu, when present, suggests choices from a supplied outline. Tailor them to the story in dialogue.
- **clarify** preserves the current answer. Both blocked states have zero frames, no production timeline and no permission to work. Return only consequential questions to the user. Fill missing technical inputs from already established facts or a defensible declared model. Never ask the user to encode keys. If geometry must be inspected after an answered interview, use a plan-only research step first and keep production closed.
- **offer** asks once about the in-chat route. **diagram** displays it and waits. Both block research and production. Keep the same brief and pass the latest state via `--previous`. No response, a different request ID or a stale diagram cannot start the job.
- **plan** is writing or planning only. **preview** and **final** are production scopes. Check production_allowed. Explain the current treatment, then proceed in scope without another sign-off. The planned load list and external_calls of the local parser are neither a usage log nor financial authorization.

## Route choice in 4.4

Use the full normalized brief at every call. Omit top-level `workflow` until the user decides. Supply `{"request_id":"current-id","choice":"skip"}` only for an explicit skip, or `choice: "show"` for a preview. The ID must equal `intake.request_id`. Keep the original interview response intact. Put the route reply outside the intake. The helper does not authenticate a user's message.

On show, [SeeCode](../../seecode/scripts/route_preview.py) returns a small flowchart and its Mermaid text. Show only the numbered diagram in chat. Localize the wording and shorten long answers to useful actions. Preserve user locks, selected engine, intended format and success test. Do not execute the proposed work. For a correction update the actual answers, scenes and applicable controls, then show again. State the change in one line if it is hidden by a shortened label. On explicit start pass `choice: "start"` with the exact `diagram_hash` of the displayed state in `workflow`. Pass that state via `--previous`. A changed brief needs a fresh diagram. After resolving the choice, omit the transient command and carry the last returned state through internal development. Further independent edits start with a fresh ID. Neither choice grants any new spending, engine or publication rights.

## What changes because of the reply

Map the natural reply into intent_type (observe, sequence, compare, procedure, mechanism, story or edit) and the discovery fields described in interview.md. Preserve the actual answer. Choose evidence_kind by what the viewer must inspect. Add evidence_kinds for independent secondary needs. A wildlife encounter needs species-specific structure and motion. A trajectory needs a shared reference. An algorithm needs a state transition. A measured trend needs units and a controlled comparison. Combine disciplines only if they each own a necessary visible result. Consult mechanism-analyst/scripts/analysis_gate.py for the supported evidence codes. Use factual true for additional factual work.

For a why, a how-it-works or a causal claim, set intent_type mechanism and use [the record](../../mechanism-analyst/references/record.md). The keyword fallback is only a guardrail. A deliberate narrowing to observation requires scope_note reflecting the user's actual choice and removal of the causal claim and record. Set critical_gaps to the unresolved viewer choices. Clear a question only after the actual reply answers it or delegates that decision. Technical questions belong to the crew.

- **develop** opens only the assigned research, explanatory and planning work. No rendering, spending or release. Read internal_work, revise the record, then rerun the planner under the same ID. Do not send internal defects to the customer as a new form. Preserve the last completed state when checking reuse on a revision.
- For a changed intent, update the affected action, actors, framing, evidence or test. If the exact same staging legitimately answers the changed brief, document why in intent_equivalence. For each causal link identify which different result a viewer would see if one condition changed. Keep models separate from recordings. Record why a source applies to this case.

## Scene decisions

The brief has subject, goal, output, stage, takeaway, format, fps, seconds and shots. Supply truthful facts, revision, geometry fingerprint and assets keyed by ID and content digest. Use style for render settings, material dependencies and engine versions. Keep narration and graphic timing tied to the same clock. A short illustration of the framing fields follows. This fragment deliberately has no interview and cannot authorize production.

```json
{
  "subject":"Когда размыкается контакт?",
  "goal":"motion","evidence_kind":"apparatus","output":"video","stage":"preview",
  "needs":["camera","mechanism"],"format":"9:16","fps":24,"seconds":2,
  "cinematography":{"control":"auto","base":{"target":[0,0,0.3],"span":0.9,"yaw":0,"pitch":0,"fov":38}},
  "shots":[{"id":"release","seconds":2,"visual":"Между контактами появляется зазор","file":"release.mp4",
    "camera_plan":{"intent":"contact","move":"Static","transition_in":"cut","event_offset":1,
      "question":"В какой момент исчезает касание?",
      "evidence":"Между двумя краями видна полоска фона",
      "misread":"Уход детали из фокуса похож на разрыв",
      "anchors":["fixed_contact","moving_contact"],
      "reason":"В профиль видны оба края и зазор.",
      "fallback":"Заранее изменить угол, сохранив оба края в резкости.",
      "test":"Что изменилось и где это видно?"}}]
}
```

Use actual scene object names as anchors and inspect graphic overlays separately. A `camera_plan` overrides cinematography defaults. Record controls, camera path, attention point, visual reference, permitted effects, stop, light or focus changes, meaningful timing, restart, return view and any prohibitions. Specify the responsible module for each required effect. The camera exporter handles poses and optics. It cannot itself create geometry, lights, animation, cutaways, effects, graphic layers or sound. Bind those to their respective executors.

- Use `cinematography.scene_order` for the ordered subset of approved IDs. Insert new shots before resolving that list and recalculate seconds and joins. Do not silently drop mandatory steps. Each shot retains its stable ID through reordering.
- The manual mode button by itself is incomplete. Once a choice is explicit, record camera_plan.control manual and the actual selection for each affected scene. For manual choices record start, finish, mandatory movement and latitude. Translate plain language to `move`, compatible `params` and `base`, or supply custom local `camera` keys. The shorthand `A=/DollyIn; B=05; C=auto` works with existing IDs. For C use `recommended_move` or derive a candidate from intent. Preserve confirmed decisions. Changes that leave the same trajectory need a specific `camera_equivalence` explanation. Revise any stale keys first.
- For joint direction supply exactly two distinct `alternatives`, each with move, gain, loss and optionally its own base, params and reason. Recommend one. Wait for an actual `choice` of A or B. For auto select the clearest staging, record its reason, compare against a fixed frame. For a conflict set `conflict` or `required_visible` false. Resolve before rendering. Keep the approved `resolution` and verify it. Never silently replace a locked instruction.
- See cinematographer/references/catalog.md for 60 named options, risks and parameters. A preset is relative to the reference view. Follow requires an actual path. Local keys range from p=0 to 1, use metres, Z up, vertical span at target, yaw, pitch, roll, vertical fov in degrees and focal distance in scene units. At yaw and pitch zero the viewing direction is +Y. Use independent focus with positive aperture for depth of field. Legacy projects can keep a single top-level camera and optional spaces. Supply per-shot intentions but do not mix global and local tracks.
- A still uses output still, one composition with region and reading_order instead of a time interval. The engine can bake a single view. Interactive playback uses the same event phase, explicit return and replay after manual rotation. Never seize a manual view. Reframe for each output size.
- Use cut or continue. For continue match pose and derivative, focus and apparent subject motion. Use one global track for uninterrupted velocity if necessary. Local frame i has progress i / max(1,N-1). The event is relative seconds in event_offset or relative progress in event_p. For an absolute event_frame include its previous interval_frames when retiming. Recompute any optional critical_frames window. Bounds are zero-based, end exclusive. Plan captions as shot text, voice, file relative to plan, optional start in seconds.

## Routing and timing

Use goal explain, sell, assemble, inside, motion, contact, space, compare, process, science, scale, story, logic, technical or edit. Use output site, html, video, both, plan or still. Stage eco, preview or final. Optional native runtime machine, teardown-kit or blender. The semantic specialist is content_module, while primary may name a renderer. The specific evidence_kind takes priority over broad topic labels. Use map or chart for data, ui for interface state, articulation or biology for anatomy, contact or form for body mechanics, apparatus for a single mechanism, flow for a line, section for internals, material or reaction for a photographed physical change. Check actual support before accepting the route.

Allowed needs include sources, photos, cad, urdf, assembly, character, physics, camera, audio, grade, product, lighting, performance, cutaway, biology, mechanism and microscopy. Set has_script if the script already exists. A list of planned specialists never proves execution. Announce real switches in chat. Follow the journal examples in interview.md. Verify hashes of actual Blender work in the operation log. Use Producer's local budget and quote before costs.

```sh
python3 screenwriter/scripts/timing.py STATE.json --plan PLAN.json
node cinema/scripts/export.js PLAN.json TRACK.json
blender -b --factory-startup --disable-autoexec TRUSTED.blend --python-exit-code 3 --python studio-3d/scripts/camera_track.py -- STATE.json PLAN.json TRACK.json NEWDIR --width 540 --samples 5 --render all > studio.log
python3 visual-qa/scripts/inspect_camera.py PLAN.json TRACK.json NEWDIR/evaluated.json REVIEW.json
```

Use a trusted, self-contained Blender scene with the actual materials, objects and animation already present. The adapter verifies the production decision, exact source hash, timing and evaluated poses. It creates a new perspective camera with sampled orientation, lens and focus. It disables motion blur and sets the start at Blender frame 1 by default, corresponding to index 0. Omit --render to bake and evaluate only, or pass comma-separated sample indices. A positive sample count selects Cycles CPU. Adjust clipping for the scale. Split multiple coordinate spaces into aligned scenes first. Inspect camera.blend and actual pixels. Sampled rays cannot validate silhouettes, transparency or title collisions. A partial or missing landmark needs review across the full decisive phase. For web controls use director/references/scene.md and cinema/references/camera.md. Verify effects supported in the chosen target.

Apply overlays and assemble distinct local clips at the shared frame boundaries. Recreate an optional --srt with timing.py after edits. Use --sidecar in Editor for separate titles, --audio for audio and --audible in QA when required. For more than 32 shots, split assembly into matched batches.

```sh
python3 editor/scripts/cut.py PLAN.json MASTER.mp4 --width 540
python3 visual-qa/scripts/check_video.py MASTER.mp4 CHECK.png --plan PLAN.json --decode
python3 visual-qa/scripts/inspect_camera.py PLAN.json TRACK.json NEWDIR/evaluated.json DELIVERY.json --video MASTER.mp4 --sheet EVENTS.png
```

Rebuild only changed camera and image dependencies and affected continuous joins. Check subsequent simulation states and the whole composite. A hash match requires an existing verified artifact. Review the event before, during and after, then in motion, muted where appropriate. Test both directions, controls and return for interactive work. Check reading order for stills. Record the observed cue, likely misunderstanding, timing, actual files and tests still outstanding. Separate technical results, internal interpretation and real viewer feedback.


## Run and account for the selected work

Start after a real answered brief and a resolved route choice. Use the same command directory as above. Read the next role and retrieve its packet before doing the work. For a named return append the planned module name to packet. Use enter, then done with the result, or failed with a specific cause, as described in interview.md. A packet reads the installed instructions and links them to the task. Loading alone creates no completion record. Dependencies can require a different order or another pass. For example, compile the camera track before baking the staged scene. At a revision, verify any reused work on its current input before recording it again.

~~~sh
python3 director/scripts/activity.py STATE.json RUN.jsonl next
python3 director/scripts/activity.py STATE.json RUN.jsonl packet
python3 director/scripts/activity.py STATE.json RUN.jsonl report
~~~

## Explanatory review

Review each requested artifact in its actual environment. Make OBS.json with artifact_sha256, review_hash from the current state, inspection describing method and viewport, label_visible for models and links keyed by witness ID. In each link give where, seen and alternative_excluded in your own words. Record a contradiction truthfully. Note any visibility_review or visible_exception and verify the time_label_visible if applicable. For HTML check real_browser, action_checked and return_checked. For video check decoded, normal_speed and with_required_audio against the brief. For a still check reading_order_checked. These flags describe actual review steps. Never fill them in advance. Log the reviewed file itself for visual-qa. For Blender include the saved scene, render log and actual evaluation. For other engines omit --camera.

~~~sh
python3 visual-qa/scripts/inspect_explanation.py STATE.json RESULT.html VERDICT.json --kind html --review OBS.json --journal RUN.jsonl --camera PLAN.json TRACK.json NEWDIR/evaluated.json
~~~

Run separately for each output. Exit 2 requires revision, 3 indicates missing review and other nonzero statuses indicate invalid input or an execution error. An internal pass records checks only. The audience test remains open until an actual viewer can point to the evidence and explain or predict the outcome without being led. A model can demonstrate its own assumptions. Its animation cannot independently validate those assumptions.
