---
name: social-selects
description: Select takes or moments from a folder of clips, photos or existing edits for a social story. בחירת שוטים.
---

# From footage to a story

Use `@@SET@@` and `@@CALL@@ creative look FILE...` on authorized shots for scene samples, possible space for type and recurring features or exceptions. Inspect the indicated frames in context. A sampled contrast estimate cannot establish legibility on an export, nor can a repeated color establish taste.

Use `@@SET@@`. Start a new project via `@@CALL@@ init PATH "brief" --brand NAME` if needed. Register sources with `@@CALL@@ ingest PATH FILE... --use review --evidence "source and authorized uses"`. Open the contact sheets under PATH/contact. Watch contiguous portions, including leading and trailing handles, before locking a cut. Contacts alone cannot reveal delivery, focus changes or clicks.

- For speech use `@@CALL@@ asr INPUT PATH/words.json --language he` (or en). Index each source separately with `@@CALL@@ index PATH ID PATH/words.json`, then `@@CALL@@ search PATH "phrase"`. Search returns overlapping windows for orientation. Correct names against the audio and written evidence. For multiple speakers use `@@CALL@@ diarize INPUT PATH/speakers.json`.
- Compare takes by story value first. Mark the point proved, what can be seen, the best complete line, emotional credibility, audio intelligibility, space for crop and type, continuity and permissions. If the best wording has poor visuals, use the voice with an honest cutaway. Do not trade a correct line for a sharper but misleading take.
- Record ranges in source seconds using `@@CALL@@ select PATH ID START END "why this beat"`. Add `--reject` for meaningful alternatives, including obsolete offers. Keep enough surrounding material to hear every word. Use pauses or waveform valleys to refine boundaries and audition both sides of every join.
- For photos omit timestamps with `@@CALL@@ select PATH ID "why this still"`. Select a lead, detail and payoff from the original IDs and document the focal point in the layout. For a Reel, choose an opening that earns attention and a closing that resolves it. Assemble an edit list using the original timebase. Keep a rejected shot if it supplies unique evidence for a different brief.
- Hand off sources.json, selects.json, cited transcript ranges and a concise editorial rationale. Avoid auto-ranking by loudness, beauty, sharpness or file order alone.

Use `--beat NAME` on a select for a named timeline slot. A new pick replaces the previous pick for that slot. Preserve unused alternatives with `--alternate` and use `--reject` for unusable takes. Use `@@CALL@@ choices PATH` to see current decisions. When auditioning two permitted versions use distinct slots for each opening. Show the supporting frame, spoken words, exact original range and trade-off. Honor a request to wait before cutting.

Check the confirmed choice of framing, people and movement before ranking shots. Give a source time and a reason for the recommended take. When a manager profile is authorized, use `@@CALL@@ resolve PATH CHANNEL --placement PLACEMENT --manager ID` for each relevant channel (visual, voice, idea or sound). Include --job and --collection where applicable. Read social-taste for conflicts or updates.

Read the local install report at `@@REPORT@@` for available features. Keep client files local unless sharing is explicitly approved. The bundled example uses a sample font, never a default brand.
