---
name: social-taste
description: Infer an account’s visual and editorial taste from references, prior posts and feedback, or revise its project profile.
---

# Taste and brand evidence

Work in the specified brand's project. Never use another client's material as a default. Use `@@SET@@`. If the account has an owner guide, retrieve it now and verify revision and claims again before delivery. Keep private notes out of public files.

1. Inspect actual approved work and any rejected examples. Look at opening and closing frames, typography, pace, pauses, cropping, sound, point of view, phrasing, recurring decisions and what the brand never promises. A reference sent for lighting alone is evidence for lighting alone.
2. Build a compact comparison. For each element record the source, observable detail, reason if known, where it applies and confidence. Separate brand requirements, a person's confirmed preferences, current campaign constraints and your hypotheses. Frequency and engagement are clues. A choice of an entire post cannot prove a preference for each design detail.
3. Use `@@CALL@@ taste PATH candidate "scope" "source id or quote" "observation"` for hypotheses. Treat them as choices to test. Use `confirmed` only for explicit evidence, with `--reason` only when stated. Record a one-off as `exception`. Retire or narrow a rule with `rejected` or `confirmed` and `--supersedes ID`. Preserve earlier evidence. Only the latest applicable, confirmed, non-superseded decision is a rule.
4. When the choice actually matters, compare two small previews changing one variable, such as first frame or tone. Use the answer at its stated scope. If the client says “less salesy here”, fix this draft. Do not set a permanent ban on calls to action. If no references exist, produce a clearly provisional direction and one compact alternative from the brief.
5. Save a brand-specific working profile in the project. Include visual examples, actual spellings, voice, available assets, source links and decisions to recheck. Apply feedback to the current deliverable immediately. Do not change global memory, the master guide or unrelated projects.

Read the local install report at `@@REPORT@@` for available features. Keep client files local unless sharing is explicitly approved. The bundled example uses a sample font, never a default brand.
