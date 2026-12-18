# Visual Lab 4.3 · Putting the explanation on screen

## Plan from the audience's question

The operator starts with the user's words and the visual evidence identified by the mechanism analyst. Ask what would distinguish the intended reading from another plausible one. For a character, the evidence might be a gaze moving to a second object. For a process, it might be a state change inside an assembly. In a map it might be a spatial gradient between two stations. Pick the view only after naming that difference.

Draw a simple still with the cause, relevant reference and visible result. If it already explains the action, let the action carry the shot. Compare it with one genuinely different view. Explain the gain and what disappears in normal language. Automatic direction chooses one and moves on. Joint direction waits for the choice. Manual direction retains the user's limits and any freedom between them.

### Questions a real crew should settle

| Decision | Frame to try | How it might lie |
|---|---|---|
| Which route did it take? | Establish the whole route before following the same moving marker past a branch | A tracker can erase the stationary origin and imply false speed |
| Did the edges meet? | Look side-on across the gap and keep both edges sharp. Hold before and after the instant of contact | Overlap in perspective can look like contact |
| Where did it begin? | Set the environment, keep a place marker in view as its local detail becomes readable, match back to the same marker | A dramatic cut can imply an unrelated interior belongs here |
| What changed first? | Keep both actions in one view or align two clocks. Hold the frame through the discriminating instant | Separate close-ups can invent a causal sequence |
| Why does a surface look different? | Keep light, exposure and viewing angle fixed. Use a matched comparison if appropriate | A glare moving with the camera can impersonate a material change |
| What did the observer notice? | Compose subject and target along a sightline. Let the audience discover the cue in time to read the response | A reaction alone cannot identify its cause |
| What happens outside the visible spectrum? | Add a supported measurement or clearly labelled schematic with a legend and common reference | Simulated colors or particles can be mistaken for direct observation |
| Does action recur at another scale? | Carry a local feature across the transition, indicate the new length and time scales, return to its original position | Apparent travel can invent a physical path or a real speed |

These patterns are independent of topic. A wildlife sequence might require distance, a clear view of two actors, a verified anatomical inset or no inset at all. An impact might require a stable wide view, a synchronized side angle or a qualified force model. Reframe the same subject differently when the question changes. Never impose a mechanical threshold, a microscopic cutaway or a counterfactual on a story that has none.

### Match attention and cause

- **Context.** Locate the subject, environment and stable reference. Avoid showing a camera arrival while the viewer must spot an early change.
- **Access.** When the hidden step matters, use a motivated cut, local transparency, section, matched magnification or time change. Keep a bridge landmark where it is truthful. Label a reconstruction and any discontinuity. A close-up of unchanging texture cannot show an unmodelled interaction.
- **Decision.** Leave a clear line of sight to the competing outcomes. Keep orientation and screen direction credible across cuts. For a comparison, lock camera, lens, light and focus through the important window. For pursuit, indicate the stationary frame of reference first. If the action is irreversible show the complete first pass before any labelled replay.
- **Consequence.** Rejoin the original landmark in the same orientation where appropriate. Ask the viewer to point to a change, explain it, or predict what happens if one relevant condition changes. Do not write a false counterfactual to create suspense.

These are editorial functions, not four mandatory shots. A still can stage them in a readable order. An interactive can let the user control one cause and restore a matched reference. A single continuous view can serve all four.

## Executable shot fields

Continue using Director's camera_plan fields. Author the shot in the conversation, never ask the user to enter JSON. The following extension is optional for older projects. For explanations apply the relevant safeguards to each consequential view. Bind physical anchors to actual geometry, separately checking any overlay in the delivered composite.

```json
{
  "intent":"contact",
  "control":"auto",
  "anchors":["slot_front","slot_back"],
  "base":{"target":[0,0,0],"span":1,"yaw":0,"pitch":0,"fov":45},
  "staging":{
    "hold":true,
    "axis_note":"Keep the two slots on the same side of the guide as in the master.",
    "light":"Raking light to separate the edges, unchanged through the comparison.",
    "focus":"Both slots must stay sharp.",
    "pair":{"ids":["slot_front","slot_back"],"points":[[0,-0.08,0],[0,0.08,0]],"width":360,"min_px":8,"margin":0.05}
  }
}
```

This fragment tests two hypothetical edge coordinates, in metres, at a comparison instant. Supply the actual question, visible cue, likely misunderstanding, fallback and time from the real brief. With a 9:16 target at width 360 the profile collapses the two markers to the same location. The overhead view separates them by 102.4 pixels. A requested profile remains locked and requires a decision for an inset or a revised angle. The 8 px minimum and 5% safe area are example viewing constraints, not universal thresholds.

| Input | Effect |
|---|---|
| `intent` | origin, orientation, contact, path, inside, order, contrast, change, scale, detail, data, reaction, reveal, return or observe. Sets the first fixed choice, contrasting view and check. Use a purpose-built view when the catalogue cannot express the requirement. |
| `staging.axis` | Optional emphasis. height favors a profile, plane overhead, depth an oblique view, reference the supplied reference pose. A pair with poor separation can rule out a candidate. For a mandatory pose use locks. |
| `staging.motion_gain` | Describe what movement specifically reveals. For an unspecified auto view, allows a motivated approach, arc, reveal, return or follow where available. Following needs a path from the scene. The choice remains fixed for stills and protected evidence. A repeated automatic cut with the same move, gain and cue calls for revision. |
| `staging.hold` | Require an unchanged pose, lens and focus. Defaults to the entire shot when true. A narrower absolute `camera_plan.critical_frames` interval [first, endExclusive) must contain event_frame. Recompute the interval after retiming. Hold is tested against local keys. Use an actual fixed segment and verify the delivered event. |
| `staging.pair` | Require the two specific points to be in frame and separated at a fixed comparison pose. Include two distinct IDs from anchors, two measured or modelled world XYZ points, review width and minimum projected distance. Optional fractional margin defaults to zero. Account for the final presentation scale and rerun per intended output. Do not use two coincident contact points to require a positive gap at closure. Test visible edges or a relevant instant before closure instead. |
| `staging.bridge` | Require the named landmark in the immediately previous and current anchor lists. For unrelated worlds, use an explicit labelled cut without asserting a common landmark. |
| `staging.locks` | Optional canonical move name plus start and end subsets of the numerical local keys. For example `{"move":"TopDown","start":{"pitch":90},"end":{"pitch":90}}`. Use explicit trajectory keys for exact endpoints in world coordinates. A disagreement requires correction or a user decision, never silent substitution. |
| `staging.axis_note`, `staging.focus`, `staging.light` | Production notes for camera, lighting and QA. Implement actual optical values in base or keys and supply lighting assets to the renderer. These notes alone have no effect on pixels. |

The planner stores `camera_plan.coverage` with the question to test, cue, risk, references, up to two fixed options with numeric poses, suggested view and any projected pair estimate. It chooses the first feasible fixed view only when the view is delegated and unspecified. Supplying an explicit move, a manual start or end, a joint choice or an authored path preserves the decision and checks constraints. A legacy shared track keeps its global clock. Split out a local shot to use a protected local hold or projected pair. When changing a prior automatic strategy, author new staging from the current source brief rather than treating already compiled keys as new instructions.

The planner operates on normalized records. If geometry, an artistic rationale or a comparison interval is missing, the crew should supply it within the existing brief. Only return to the user for a genuine question of intent or permission. For a fixed angle that hides the cue, try an allowed alternative or a clearly identified inset. Where the user forbids both, preserve the instruction and report that the event cannot be verified.

## Inspect the result

A projection is an estimate on a single plane of observation. It does not account for occlusion, silhouettes, motion blur, camera clipping, depth of field, overlays or compression. Never accept a shot solely from the estimate. Review the actual pixels before, during and after the change, then view the sequence in motion at its intended size. Check readability muted when the statement is visual. Verify each transition, manual return, replay and identity of the cue. A moving actor must be checked for the entire decisive interval. If the cue disappears, restage or mark the limitation before claiming success.
