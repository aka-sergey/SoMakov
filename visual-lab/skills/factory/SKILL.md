---
name: factory
description: "Visual Lab 4.4. Simulate a production line with real discrete events, compare throughput, queues and bottlenecks or build an offline 3D factory. Производственная линия, такт, очередь, узкое место."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

When explaining a queue, retain the same work item and clock from arrival to release. Compare the upstream supply, the local constraint and downstream capacity. Verify a suspected cause by varying that condition in a matched run when feasible. Show whether the queue clears, shifts or persists. A crowd of icons alone cannot identify the limiting station.

# Production flow
Use the conversation and Director's requested stage and format. Keep the brief in chat. An estimate can stop at a measured headless run. Build a viewer only when the viewer will benefit from exploring the line. Use the user's language in captions and visible labels.

- Pin product, demand period, unit, shifts, station order, cycle and batch sizes, buffers, yield and downtime. Preserve evidence and label estimates. One token can represent several units. Explain per-token, per-unit and daily quantities separately. Use references/process.md only to choose assumptions.
- Prepare trusted spec.js in scratch. For the schema or a custom machine see references/production.md sections Spec and Kit. Load only one relevant example. Use references/des.md for model semantics. Use positive cycle times, distinct station IDs and an acyclic route ending at one sink. Each input must fit the receiving batch. A blocked model may ship zero.
- For a reproducible check run `node scripts/check.mjs spec.js --days 5 --release capacity --seed 7 --json` from the staged skill. This CLI flag affects only this run. Keep seed and release identical in the spec and page. Record units, forecast period and warmup. Change one parameter on a copy, rerun with matched seed and compare actual results. Vary seed for uncertain stochastic comparisons. Reuse unchanged runs by spec, engine and options hash.
- For HTML use `node scripts/build.mjs spec.js NEW.html`. For requested film use scripts/record.mjs, select framing and duration from the approved timeline and check against the same events. See references/production.md for page and review details. Confirm offline loading, compare HUD and forecast at matching time windows and verify the bottleneck by tracking a unit.
- The DES estimates capacity under stated assumptions. Never present it as observed plant output. Keep measurements and unverified assumptions distinct.
