---
name: social-design
description: Write or design Facebook posts, Instagram carousels, Story sequences or Reel covers from approved materials. עיצוב קרוסלה ופוסט.
---

# Design for the placement

Preview one controlled alternative in context. For photo-led work, check the actual negative space with `@@SET@@` and `@@CALL@@ creative look PHOTO`. Respect the subject, approved brand kit and final crop. If neither ink works in the tested areas, try a title outside the photo. Use [the blind workflow](../social-taste/references/edits.md) on request.

Use the current brief and approved visuals. Anchor the opening to one concrete detail the viewer can see. Give them a reason to keep reading. Remove filler, validate any numbers, and finish on one useful decision or invitation.

- **Facebook**. Give context in natural paragraphs, show the relevant detail in one image and use a real link when helpful. The picture need not repeat the full post.
- **Instagram carousel**. Make the cover work alone. Each next card answers a question raised by the last. Alternate an overview with a specific crop or marked-up object. End with a useful takeaway. Include numbered images, copy and one visual description per slide.
- **Story**. Design a short sequence with a real interaction in mind. Leave space and describe the intended native sticker separately. Do not draw a fake interactive control over the media.
- **Reel cover**. Pick a legible expression or demonstrative action. Verify the title at grid size and preview the crop used by the target account.
- **Hebrew**. Set lang=he and dir=rtl, use a tested Hebrew font and isolate mixed-language tokens with bdi. Start the thought in Hebrew, break at phrase boundaries and inspect punctuation, digits, acronyms, prices and line endings on the exported pixels. Typeset all exact text on editable layers.

Set `@@SET@@`. Author a trusted local HTML file with local assets and one fixed-size element per slide marked `data-card`. Put `data-check` on the text boxes that should be checked for overflow. Use `@@CALL@@ cards FILE.html NEW_DIR 1080 1350` or `@@CALL@@ capture FILE.html NEW_DIR 1080 1920`. These are working sizes. Check the actual placement before final export. Use `@@CALL@@ node script.cjs` for Sharp transforms. Run layout again after copy revisions and compare the affected cards. Keep editable source and the font license.

Create missing illustrative assets only when appropriate. Distinguish a staged or synthetic illustration from evidence. Avoid implying an illustrated person is a real client. Never use a customer file as a demo without permission.

Even when called directly, resolve the named brand and current project first. Before a new design, initialize a private project if necessary. For a finished design, register assets and use `@@CALL@@ design PATH PAGE.html exports/V1 WIDTH HEIGHT`. Paths are relative to PATH. Register CSS, fonts and SVGs with `ingest PATH ... --document --use cleared --evidence REASON` only when their use is supported. The browser reports resources it reads. Use separate files for licensed media, never embed untracked images in HTML. Mark an intentional overlap only with a nonempty data-overlap-reason. Check the full export visually, including text interleaved with numbers. Preserve the approved editable before changing a layer.

For a production handoff, always run social-review and its delivery steps. If the user requests ideas or a preview, stop there.

Check visual and voice decisions separately before selecting the crop, layout and opening line. Show which choice changes because of the profile. When a manager profile is authorized, use `@@CALL@@ resolve PATH CHANNEL --placement PLACEMENT --manager ID` for each relevant channel (visual, voice, idea or sound). Include --job and --collection where applicable. Read social-taste for conflicts or updates.

Read the local install report at `@@REPORT@@` for available features. Keep client files local unless sharing is explicitly approved. The bundled example uses a sample font, never a default brand.
