---
name: social-reel
description: Cut and finish short social video from footage, including voice cleanup, timing, vertical versions and captions. עריכת ריל וכתוביות.
---

# Social Reel

On a returned cut inspect both timelines and review audio changes separately using [the edit workflow](../social-taste/references/edits.md). A shorter runtime alone cannot tell you which pauses should go.

Use the shot ledger from social-selects or review the source directly for a single edit. Set `@@SET@@`. Run the bundled FFmpeg commands through `@@CALL@@ ff TOOL`. Keep originals read-only.

1. Use `ff probe` on the originals before planning. Check orientation, HDR, variable frame rate and microphone layout. Reframe around the subject. Compare a still before and after any color conversion.
2. Start with `@@CALL@@ ff render --init PATH/timeline.json`. Replace the sample with actual ranges in clips, frame size and frame rate. Remove unrelated stages. Use `transition: {"type":"none"}` for straight cuts. Keep the source-to-output map, including any retiming or overlaps. Check the plan and render through build as described below. Export XML or FCPXML in a separate call with `--export-timeline FILE`. That call exports only the sequence.
3. Compare voice cleanup at equal loudness. Use DeepFilterNet for noisy speech where it helps. Check joins, peaks and intelligibility. Use cleared music or an original cue from Sound, keep it under the speaker and let the ending resolve. Record the source and mix choices. Never invent a quote or a promise with a splice.
4. Keep the clean master. Recheck the final audio against the original words, update cues after every timing change and write a corrected SRT. Preserve names and digits. Group at the natural breath. For Hebrew, use a real Hebrew font, RTL marks at both ends of each line and ASS encoding -1 where supported. Put callouts on their own track. Inspect a short proof with punctuation and mixed text. Try `@@CALL@@ ff caption MIX --ass SUBS.ass --fonts-dir FONTS -o REEL.mp4`. For switchable subtitles use the uncaptioned mix with `--mode mux --srt FILE.srt:heb`.
5. Inspect the rendered edit under actual placement controls, check all joins, listen to the exported audio and review with the sound off. Verify the final file using social-review. Disclose any unavailable playback check. Keep a cover and post text alongside the final deliverable.
6. For a straight-cut handoff with local source clips at the same integer frame rate, use `@@CALL@@ sequence edit.fcpxml NEW.blend` after exporting the FCPXML from ff render. This saves and reopens a Blender Video Editing project and checks both tracks. Keep the timing sheet and original files. Include captions, music and finishing instructions separately.

For a deliverable, resolve or create the private project and use `@@CALL@@ build PATH PLAN.json --plan-only`, then `@@CALL@@ build PATH PLAN.json`. Use a fresh output inside exports and explicit numeric in/out seconds, relative to the plan. Register permitted caption files, overlays, fonts and other inputs individually. Retain a clean master and render a second plan referencing it for captioned delivery. Do not re-ingest intermediates as new originals.

For two requested openings, build straight cuts with one opening clip of equal length and the same continuation. Run `@@CALL@@ audition PATH exports/A.mp4 exports/B.mp4 --join 2.2 --reason "first trade-off" "second trade-off" --pick A --output alternatives.html` using the actual join time. If captions are requested, include `--captions exports/A.srt exports/B.srt --language he` with the appropriate language. Use an explicit none transition. Bake timing changes into the clips first. Compare on a phone with and without audio. Stop for the user's choice. The local review page and source names are private.

Check the manager's current opening, cadence and sound choices. Test uncertain preferences with a short alternate cut using the same material. When a manager profile is authorized, use `@@CALL@@ resolve PATH CHANNEL --placement PLACEMENT --manager ID` for each relevant channel (visual, voice, idea or sound). Include --job and --collection where applicable. Read social-taste for conflicts or updates.

Read the local install report at `@@REPORT@@` for available features. Keep client files local unless sharing is explicitly approved. The bundled example uses a sample font, never a default brand.
