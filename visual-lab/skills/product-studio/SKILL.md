---
name: product-studio
description: "Visual Lab Product Studio. Create interactive product viewers, variant comparisons, guided product demos and offline robot kinematics previews from structured model data."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

Let the viewer try an action, observe which part changes and reset to a reference state. Keep the same framing for a comparison. Check whether a change of lighting or a hidden variant could be mistaken for product behavior. A simulated response needs a clear label and cannot substantiate a performance claim.

# Product Studio
Use Director's brief. For an unspecified commercial demo start with one object, one useful interaction and a reset. Use the existing project stack. Keep the approved model, branding and framing stable between variants. Separate confirmed options and prices from mock data. Prefer large touch targets, accessible labels and reduced motion. Never invent a hidden side from a photo.
- For a real GLB route through graphics, fit camera to world bounds and frame selected parts on resize. Preserve authored materials, UVs and names. Apply reversible variants by ID, never by approximate color. Check inactive variants, keyboard operation and offline dependencies. Reuse state for a clean video without UI.
- For a lightweight robot joint explorer use python3 scripts/viewer.py MODEL.json NEW.html [TITLE] with the cad robot.py output. Keep viewer.py, viewer.html and fk.js together in scripts. No network. The drawing connects coordinate origins, not exterior surfaces or physical link lengths. For realistic bodies use supplied meshes and joint-local visual transforms. Continuous joints use one display turn. The solver is unit-aware forward kinematics only. Test a known pose. Select the most explanatory view for each joint. A native teardown request still needs teardown.

## Director handoff
Reuse a single CAD tree for audience controls and film. In Node load the CommonJS function from scripts/fk.js. Call solve(model, values) with joint names mapped to metres or radians. Link rows expose child, world p, row-major R and clamped q. Call solve.visuals(model, values) for world visual origins and rotations, joining by link and index. Local points transform as p + R × (scale × point), with scale applied componentwise. This does not load meshes. Keep the master tree private. The HTML embeds joint data and optional public source credit only. Check an extended pose, reset and reduced motion. Localize the template for the audience.
