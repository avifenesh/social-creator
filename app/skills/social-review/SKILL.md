---
name: social-review
description: Review a social draft, compare a revision or prepare a private handoff for approval.
---

# Review before handoff

Use `@@SET@@`. Resolve the exact draft, audience, placement and source versions. Keep owner guidance private. Confirm the right voice, source links, names, numbers, evidence and any real promise implied by the ending. Re-read any required owner guide and run its current revision check on all public words.

- Run `@@CALL@@ preflight PATH`. Resolve flagged sources from written evidence. Record confirmed use by scope in sources.json. Contact sheets, captions, music, faces and voices need separate consideration. The manifest cannot grant rights or publication authority.
- Inspect every slide at phone size. Preview crops and the current interface. Watch the final video with and without sound, compare the first and last frame plus each cut to the edit list. Fix clipped consonants, subtitle drift, distorted faces, unreadable mixed text and accidental repetition. Look for personal data in moving screens and reflections, audio and metadata. A static blur cannot cover motion.
- Use `@@CALL@@ ff look FINAL --safe reels --at SECONDS -o FRAME.png` and `@@CALL@@ ff check FINAL --platform reels --content`. Guides are estimates. Verify optional warnings manually. Only call something listened to, viewed or approved when it was.
- Save `@@CALL@@ snapshot PATH "reason"` before changing a JSON plan. Inspect `@@CALL@@ diff PATH OLD_SNAPSHOT`. Restore the affected JSON from its files map if needed. Also preserve editable design and media files under versioned names. Compare first and last export with `ff check NEW --compare OLD` or hash unchanged carousel pages.
- Deliver the upload-ready draft, plain-text copy, alt text, timed captions as applicable, and a separate private editable folder. `@@CALL@@ package PATH FOLDER` writes a draft inventory to a fresh delivery folder. Keep raw materials, private sources, approval notes, signed continuation files and client details out of the upload set. State anything still unverified. A draft is never approval to send or publish.

Read the local install report at `@@REPORT@@` for available features. Keep client files local unless sharing is explicitly approved. The bundled example uses a sample font, never a default brand.
