---
name: cad
description: "Visual Lab CAD. Parametric geometry, dimensioned mechanical parts, assemblies, URDF robot kinematics, units, joint limits and engineering exports."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

Give the camera team the part IDs, datum, contested clearance and poses that would separate engagement from apparent overlap in projection. Measure the signed gap on the model at the relevant poses. Preserve the same section orientation. Mark exaggerated clearances and avoid turning geometric fit into a load prediction.

# CAD
Keep measured, documented and assumed dimensions distinct. Prefer manufacturer files. For robot descriptions use metres and radians, preserve local axes, parent-child transforms, zero pose and link names. In other work label units explicitly and convert once at the boundary.
- Run python3 scripts/robot.py INPUT.urdf NEW.json to extract a rooted tree and mesh declarations without resolving external files. This preview supports fixed, revolute, continuous and prismatic joints. Stop on unsupported/mimic joints. Use product-studio for exploration. Verify zero pose and one joint at a known displacement. Kinematics do not predict balance, load, or safety. No commands to hardware.
- For machinable solids choose an available CAD kernel such as build123d or FreeCAD. Define named parameters, datums, constraints and mating faces. Model the envelope, interfaces, holes, then fillets. Validate extents against independent dimensions, solid count, clearances at motion limits, wall thickness and interference. Keep manufacturing tolerances explicit. If no kernel, offer parametric source with unverified status. Never rename triangles as STEP.
- Deliver requested formats only. Reopen STEP and compare volume and extents where possible. For STL state units and check watertightness. For GLB keep part identifiers. For exploded illustrations separate display offsets from engineering coordinates. Never infer hidden details from a single view.

## Director handoff
Record the source revision in researcher and reuse the extracted tree by source_sha256 and parser version. Keep meshes as the original filename index. visuals maps each link to local geometry records with visual index, xyz, rpy, kind and dimensions or mesh scale. Apply signed mesh scale before the local visual rotation and translation, then the link frame. Check mirrored normals, unsupported flags and missing files. Cache mesh content separately, since it can change independently of the URDF. Keep local paths private. For a schematic pass just the joint tree to product-studio. For a native teardown retain these transforms when binding verified meshes. Never substitute a base variant as proof of EDU details.
