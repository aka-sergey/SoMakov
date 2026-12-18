---
name: screenwriter
description: "Visual Lab 4.4. Turn a photo, product or technical brief into a timed original multilingual script, voice, shot plan, storyboard or frame-aligned UTF-8 SRT captions."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

Before writing dialogue, name the decisive visible action and where the viewer can point to it. Build the shortest explanation that preserves it. Introduce a landmark, reveal the interaction or rule, then relate it to the outcome. A fixed comparison can do this in one shot. Where useful, let viewers predict what would change under a different condition. Leave room to see the answer before naming it.

# Screenwriter
Use the existing conversation in the user's language. Reuse Director's takeaway, facts, audience, duration and output. Send only material unresolved choices to Director. ECO returns one concept or the requested script in chat. Skip rendering until production is requested.

- For a causal explanation, open on a question or consequence and reveal the supported relationship. For a sequence, show the order without implying cause. For a 15 s social ad try 2/4/6/3 s. Tie claims to evidence from the user or Researcher. Separate simulation and reconstruction from observation. One photo supports visible details only. Avoid invented testimonials and unnecessary calls to action.
- Give each shot a stable ID, visual action, seconds, optional voice and a short caption as needed. Include only relevant asset IDs. State which detail answers the viewer's question, the likely confusion and what must remain in view. With Cinematographer and Cinema, carry the selected camera_plan into the shared timeline. For a still use a region and reading order. Preserve existing manual directions. Keep a decisive comparison continuous or ensure that paired views share the same time and scale. Verify intelligibility without sound. Preserve pronunciation, time the actual take and shorten text before speeding speech.
- Validate a plan or Director state with `python3 scripts/timing.py state.json --plan plan.json --srt titles.srt`. Both output flags are optional and require fresh paths. Keep plan beside state. The same cumulative frame boundaries drive Editor and caption times. Retime effects and cues after a revision. Check every speed or line-wrap warning.
- Default SRT uses text. For an approximate spoken transcript use `--field voice` and align to the recording before delivery. Neither format generates speech. Pass the shared plan, changed shots and any dependent joins to production. Keep the existing clock for HTML and movie.
