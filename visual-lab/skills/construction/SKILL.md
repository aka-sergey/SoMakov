---
name: construction
description: "Visual Lab. Reconstruct furniture or buildings from measured references, prepare exploded views, order assembly steps, inspect sections, and check box clearances or DXF plan lines. Сборка мебели, дом по чертежу, разрез, венцы."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

Show which surfaces align and what physically prevents the next step until the alignment is correct. Keep one edge or axis visible from approach through seating. Where the connection is concealed, match the exterior to a documented section and return to it. Demonstrate a constraint only when the design supports it.

# Construction
Work from the existing conversation. Use the user's language. Never create a configurator for the brief. Return consequential decisions about intent or private constraints to Director. Check accessible facts directly and label approximations.

- Identity and scale first. Prefer the actual revision, manual, CAD or measured plans. Compare units, dimensions and silhouette in two views. A photo cannot identify hidden joints, depth or tolerance. Keep a dimension ledger with source, revision, units and status per measurement. Keep inferred dimensions visible as estimates.
- Pick the cheapest convincing proof. For a product photo check the silhouette and an assembly joint. For a home align both floor outlines, height marks and stair void before making walls. For assembly prefer a stable camera during the ambiguous step unless an explicit direction calls for another view. Highlight only changed pieces. Preserve contact faces, distinguish display offsets from insertion paths. Validate tool access separately.
- For metric boxes, horizontal timber courses, sections, measurement or a line drawing open references/geometry.md and use scripts/construct.py. Share the resulting scene with Director. Preserve identical IDs in web and film. Use dedicated CAD or native teardown if required. The box scene is not a substitute for requested CAD, exact joinery or a native teardown.
- For IFC use available IfcOpenShell to select by storey, retain GlobalId, project units and transforms, then link tasks to products. For a scan trace and check a control length. A single floor plan cannot establish construction order. Use approved project stages or mark the sequence illustrative. Do not infer structural performance or claim compliance.
- For repeated runs cache geometry by source hash, scale and parameters. Check collisions before promising motion. Distinguish analytical tests, assumed clearances and visual QA in the final answer.
