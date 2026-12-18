# Local SDR mastering

Stage only the required files. Inspect source duration, audio and colour space. Use one trusted local square-pixel, even-sized SDR video master with timeline beginning near zero, optionally one aligned audio track. Supply the existing plan with seconds, fps and optional format. Run `python3 scripts/finish.py plan.json IN.mp4 NEW.mp4`. Requires FFmpeg/ffprobe with libx264 and AAC. Skip this pass for HDR, subtitles as streams, multiple tracks or a lossless delivery.

The following fields are optional. Times are absolute seconds from the first frame. Derive event times from the frozen shot starts. Re-time them if a cut moves.

```json
{
 "grade":{"contrast":1.03,"saturation":0.97,"brightness":0,"gamma":1},
 "fx":[{"kind":"fade-in","at":0,"duration":0.2},{"kind":"defocus","at":1.2,"duration":0.12,"sigma":3}],
 "overlays":[{"file":"caption.png","at":0.3,"duration":1,"x":64,"y":54}],
 "cues":[{"kind":"click","at":0.3,"gain":0.15},{"kind":"sweep","at":1.05,"duration":0.45},{"kind":"chime","at":1.6,"duration":0.3,"hz":440}]
}
```

Omit unused fields. Grade is global. Scientific colour fields and legends must stay accurate, so bypass colour adjustments for such shots. Effects support fade-in, fade-out and a timed Gaussian defocus over the image. Pre-render transparent overlays at the final pixel size beneath the plan directory. They appear in list order after the image effects, with no scaling. Use a separate animation pass for tracking, kinetic type or geometry masks. A simple blur cannot model depth of field.

Cue sounds are locally synthesized, not music or narration. Existing audio is mixed with the cues and peak-limited. Prepare speech and licensed music separately before this pass. Verify duration and sync, check the first and last audible events and listen for clipping and masking. A failed master must be discarded or isolated. Use a fresh output path.
