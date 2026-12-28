---
name: social-review
description: Review a social draft, compare a revision or prepare a private handoff for approval. בדיקת טיוטה וגרסאות.
---

# Review before handoff

For manager edits or an anonymous A/B card, use [edit review](../social-taste/references/edits.md). Keep cards private. Check the correct brand, revised or withdrawn preferences, factual parity and both options at viewing size. A vote never authorizes publication.

Use `@@SET@@`. Resolve the exact draft, audience, placement and source versions. Keep owner guidance private. Confirm the right voice, source links, names, numbers, evidence and any real promise implied by the ending. Re-read any required owner guide and run its current revision check on all public words.

- Run `@@CALL@@ preflight PATH`. Resolve flagged sources from written evidence. Record confirmed use by scope in sources.json. Contact sheets, captions, music, faces and voices need separate consideration. The manifest cannot grant rights or publication authority.
- Inspect every slide at phone size. Preview crops and the current interface. Watch the final video with and without sound, compare the first and last frame plus each cut to the edit list. Fix clipped consonants, subtitle drift, distorted faces, unreadable mixed text and accidental repetition. Look for personal data in moving screens and reflections, audio and metadata. A static blur cannot cover motion.
- Use `@@CALL@@ ff look FINAL --safe reels --at SECONDS -o FRAME.png` and `@@CALL@@ ff check FINAL --platform reels --content`. Guides are estimates. Verify optional warnings manually. Only call something listened to, viewed or approved when it was.
- Save `@@CALL@@ snapshot PATH "reason"` before changing a JSON plan. Inspect `@@CALL@@ diff PATH OLD_SNAPSHOT`. Restore the affected JSON from its files map if needed. Also preserve editable design and media files under versioned names. Specify which regions and intervals may change before editing. Verify unchanged video, sound and cue times separately. Hash unaffected slides.
Run [the delivery checks](references/delivery.md) even when the request started with design or video directly. A source check alone cannot approve a draft. Never infer permission to send, post, run a trial, enable automatic sharing or contact a client.

Compare the actual final frames and copy with confirmed preferences and this job's exceptions. Treat inferred taste as optional. Route durable corrections through social-taste. When a manager profile is authorized, use `@@CALL@@ resolve PATH CHANNEL --placement PLACEMENT --manager ID` for each relevant channel (visual, voice, idea or sound). Include --job and --collection where applicable. Read social-taste for conflicts or updates.

Read the local install report at `@@REPORT@@` for available features. Keep client files local unless sharing is explicitly approved. The bundled example uses a sample font, never a default brand.
