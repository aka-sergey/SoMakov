---
name: anima
description: "Visual Lab. Educational visualization of biological structures, animal behavior, life cycles and physiology with sourced labels and optional motion. Биология, поведение животных, жизненный цикл, анатомия, масштаб."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

For a natural-history scene identify the species, life stage, environment and behavior supported by the source. Keep a recognizable individual or feature across the wide shot and detail. Separate observed behavior, inferred internal anatomy and later development. A schematic section may explain a documented process. Do not invent anatomy, intention, an observed event or a clinical outcome. Stage articulated movement with Motion Lab and use Studio 3D for selected Blender shots.

# Biological illustrations
Keep the Director brief, selected stage and viewer language. Keep each observation specific to its conditions. Prefer familiar landmarks. Mark metaphors, scale breaks, inferred boundaries and compressed time clearly.

1. Use researcher for claims and measurements. Keep stable part IDs linked to sources, species, tissue, conditions, units and uncertainty. Use references/bio.md or the single relevant specialty guide in references/neuro.md, references/pharma.md or references/molecular.md. Avoid diagnoses, claims of efficacy and unsupported anatomy. For a plan stop after the requested storyboard.
2. Stage needed parts in scratch. Use kit/iso-kit.mjs with kit/blob.mjs for contours or kit/branch.mjs for branches. Use examples/neuron/build.mjs for an interactive example. Build geometry once. Maintain the same IDs and event clock for film and web. For a scale change match a sourced landmark across the cut and check both sides.
3. For calibrated figures run `node kit/bio-audit.mjs audit.json`. Provide positive unitsPerMicron, parts with unique id, labels with text and partId, measurements with worldUnits and microns, membranes with points (an unclosed array of at least three distinct corners). Use one audit per calibrated space. For schematic work mark scale as illustrative and skip calibration. Geometric checks alone cannot validate a scientific claim.
4. Pass localized label and description to figureSvg, lang to pageHtml. Show citations and a scale cue when justified. Include a still or reduced-motion view. Check label targets, landmarks, direction of change and accessible controls. For browser tests use references/verify.md. For high-detail workflows and the .ani format see references/advanced.md. Read only the relevant section.
