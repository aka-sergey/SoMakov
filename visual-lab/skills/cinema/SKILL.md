---
name: cinema
description: "Visual Lab 4.4. camera execution. Apply Cinematographer shot plans to film and interactive views. Preserve timing, continuity and scale. Composite effects, titles, grade and sound."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

Locate the first visible change that supports the explanation. Play that interval with camera motion, reframing and post effects disabled in a review copy. If only the overlay changes, check whether a real measurement, field or state is being revealed. If a necessary interaction is absent, return it to the scene author before finishing. Compare the final track to this reference at audience size.

# Cinema

Use the current brief, shared frame clock and Cinematographer's decision for each shot. Implement the selected move on the actual subject, including holds, constraints, timing and landmarks. If a capability is missing, choose a compatible renderer within the user's constraints or disclose the conflict. A crop can supply a tighter composition but cannot generate translation parallax. Never claim an optical zoom, focus pull or physical camera move without matching evidence.

- Follow references/camera.md and scripts/camera.js. Use the same timed plan for export and replay. In a local shot, sample from the first through the last included frame with local progress i / max(1, N − 1). Do not interpolate across a cut. At a continuous boundary inspect position, angle, focus, speed and the apparent motion of the subject. Retain legacy global tracks where appropriate. Bind object IDs and units to each view.
- For a scale change, preserve an identifying landmark, match its position and direction, and mark any reconstruction. Stage a matched cut if a continuous crossing would be misleading. A fast move should end before a crucial comparison unless continuous motion is required and tested. Check the start, decisive interval, hardest join and ending before rendering the full range.
- For an interactive tour, let a manual turn take precedence. Return to the authored view only on an explicit action. Verify forward and reverse scrubbing, replay, readable vertical framing and a stable reduced-motion alternative. For a still, check only the authored composition at the target size.
- For finishing an assembled local SDR master, read references/post.md. Use scripts/finish.py for a restrained grade, fades, short blur, PNG layers or original cue sounds. Skip finishing if the master already meets the brief. Additional effects and narration require their own source material or production.
- Compare continuity across cuts, check focus, silhouette, caption safety and readability with sound off. Inspect and listen to the finished master. Check both deliveries independently when the user requested HTML and video.
