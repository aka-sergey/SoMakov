---
name: editor
description: "Visual Lab 4.4. Assemble local timed clips, preserve mixed audio, check separate subtitles, normalize framing and export an MP4 with FFmpeg or Remotion."
---

## Visual Lab 4.4 · mandatory handoff

Every new visual assignment, restart or user edit, even one word, starts with Director’s full questionnaire in one message. Ask what the viewer must actually see. Offer camera control or delegation per scene and ask “Использовать Blender?” independently. Without a real reply to this request, return to Director and wait before research, scripts, probes, delegation, spending or production. During handoffs keep the current request ID and answers. Clarify only consequential choices and respect manual directions. Before project work, follow [Director’s route choice](../director/references/interview.md#схема-перед-работой) once per request. Skip proceeds directly. Show waits for edits or start. Keep that decision across handoffs. Stop immediately on pause. Discussion and status alone start no work.

For explanations, have researcher check evidence and mechanism-analyst distinguish cause from observation before staging the camera or producing assets. Announce each actual switch in chat with its purpose. Record what ran and what it established. A planned route proves no execution.

Keep the decisive relationship in the edit. Preserve the instant the input changes, the response, and enough context to tell them apart. If two views show a replay, identify the repeated instant. Do not splice unrelated takes into a continuous causal event. Check the finished sequence muted for visual meaning and with sound for timing when present.

# Editor
Work from the agreed brief and existing master. Keep originals and reversible edits. For a correction reassemble affected clips and dependent joins, then recheck the full timeline. Preserve shot IDs, event frames, camera decisions and landmarks on the shared clock. Check every cut, duration change, overlay and audio cue against the new boundaries. Do not let a title, beat cut, crop or focus effect hide the decisive interval. Linear camera movement across a hard cut changes the intended scene. Inspect continuous joins at playback speed and check that motion is consistent on both sides. A repeated event or speed change must be recognizable as such. For a still montage use Director's photo recipe. Inspect real streams first.

- For deterministic hard cuts run `python3 scripts/cut.py plan.json NEW.mp4` with FFmpeg and ffprobe. Use Director's timeline from Screenwriter, one local file and optional start in seconds per shot. Up to 32 clips, square-pixel SDR, one video per clip. Framing is padded. Use optional `--width 640` for an economical test.
- Default is silent sources. Add `--audio` to preserve one aligned audio track per sounding clip. Other shots get timed silence. Output uses stereo AAC. If a voice line is specified, confirm it is present in that clip before setting voiceRecorded true. For interviews compare names, negations, pauses and breaths against the recording.
- Use burned true only for verified embedded titles. Alternatively `--sidecar titles.srt` validates the separate Screenwriter text file against the same clock. Stage the sibling screenwriter/scripts/timing.py with cut.py for this option. Deliver that SRT alongside the movie. It remains separate. Never claim rendered captions or narration without verification.
- For an assembled master pass plan and movie to Cinema for overlays, grade and cues. For motion graphics, multitrack dialogue, narration or transitions use available Remotion or a deliberate filter graph. Verify Cyrillic glyphs, platform margins, sound peaks, sync, frame rate, aspect, first/last frames and each cut through Visual QA. Keep the audience experience free of editing controls.
