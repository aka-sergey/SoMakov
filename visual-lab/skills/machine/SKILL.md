---
name: machine
description: "Visual Lab 4.4. Explain moving mechanisms with linked geometry and solver readings using LabKit. Механизм в движении, двигатель, кинематика, привод."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

Trace the transfer from input through the working interface to output. Show which constraint changes, where and when. If several mechanisms could yield the same visible output, use a section or a controlled model variation to distinguish them. Keep angle, position and any readout tied to the same state. Disclose a prescribed motion when there is no solved response.

# Moving mechanism
Use Director's brief, language and requested format. Refer consequential choices to Director under the same request ID. Keep decisions in chat. If the task explicitly asks for teardown-kit use teardown. For a manufacturing line use factory.

- Choose one input, one visible movement and a measurable output. Use researcher for uncertain geometry, cad for source models and references/solvers.md for relevant equations only. Record units, assumptions, reference values and any visual slow-down. Label reconstructed parts. Never imply validated machine performance from a visual analogy.
- Prove one key pose or one operating point before building the full scene. For an illustrative shaft, kit/template.html now uses LabKit.rotorStep(state, dt, params) for rotation, speed, input power and energy. Supply theta in rad, omega in rad/s, positive inertia in kg m², torque in N m and nonnegative drag in N m s/rad. The exact step assumes constant input and linear drag. Replace the model for unrelated machines. Test zero input, a known solution and time-step convergence.
- For an interactive page, copy kit/template.html to scratch and run `node scripts/inline.mjs WORKING.html` there using the staged script path. It updates that copy in place. Inline includes the kit only. Three.js, web fonts and optional HDR assets still require a network. If offline is required, locally bundle pinned dependencies with their licences, omit remote fonts and HDR loads, and verify with networking disabled. Report unavailable dependencies before promising an offline deliverable.
- For geometry and appearance read the relevant sections of references/production.md. All paths there resolve from the skill root. Bind the current camera plan to the actual subject, using current keys and asset versions. Do not substitute an automatic tour for an explicit shot. Match the user's stage. Only generate a film on request. For film or still capture use a fresh page for each reverse seek because the solver integrates forward. Match duration and frame rate to the timeline, skip unapproved downloads, sample motion and check labelled readings. Avoid unrequested film, failure modes, fixed review counts and authoring controls.
