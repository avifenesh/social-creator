---
name: social-taste
description: Learn and recall creative taste from examples, edited files, blind comparisons and corrections. Manage automatic learning, profile selection and brand preferences. טעם אישי, תיקוני עיצוב והשהיית למידה.
---

# Taste and brand evidence

For actual before/after files, a returned edit, a private brand brief or a blind comparison, use [edits and reviews](references/edits.md). For a requested blind test start with `@@SET@@` and `@@CALL@@ creative context --baseline`. Freeze the control before normal recall.

For ordinary creative work and short follow-ups, use `@@SET@@` and `@@CALL@@ creative context` even when another skill is doing the work. Add --brand KEY for an identified client. No project setup is required. If enabled, apply relevant decisions and record each meaningful user correction before answering. Keep a one-off out of the profile. Use [continuous learning](references/continuous.md) for details, controls or a change of manager. If paused, skip automatic reading and writing.

For a dedicated archive review or production project, work in the specified brand's project. Never use another client's material as a default. Use `@@SET@@`. If the account has an owner guide, retrieve it now and verify revision and claims again before delivery. Keep private notes out of public files.

For personal learning, returning managers, feedback to remember or an unseen comparison, read [learning](references/learning.md) first. Use the same manager ID across agents. Read `@@CALL@@ profile PATH --manager ID` before choosing. Compare what the manager says, makes, saves and turns down. Show what would change in the next edit. Only confirmed decisions become reusable defaults. Never infer a personal rule from one client's requirement.

For a single project or a manager who hasn't opted in, keep evidence here.

1. Inspect actual approved work and any rejected examples. Look at opening and closing frames, typography, pace, pauses, cropping, sound, point of view, phrasing, recurring decisions and what the brand never promises. A reference sent for lighting alone is evidence for lighting alone.
2. Build a compact comparison. For each element record the source, observable detail, reason if known, where it applies and confidence. Separate brand requirements, a person's confirmed preferences, current campaign constraints and your hypotheses. Frequency and engagement are clues. A choice of an entire post cannot prove a preference for each design detail.
3. Use `@@CALL@@ taste PATH candidate "scope" "source id or quote" "observation"` for hypotheses. Treat them as choices to test. Use `confirmed` only for explicit evidence, with `--reason` only when stated. Record a one-off as `exception` with --job. Retire or narrow a rule with `rejected` or `confirmed` and `--supersedes ID`. Preserve earlier evidence. Only the latest applicable, confirmed, non-superseded decision is a rule.
4. When the choice actually matters, compare two small previews changing one variable, such as first frame or tone. Use the answer at its stated scope. If the client says “less salesy here”, fix this draft. Do not set a permanent ban on calls to action. If no references exist, produce a clearly provisional direction and one compact alternative from the brief.
5. Save a brand-specific working profile in the project. Include visual examples, actual spellings, voice, available assets, source links and decisions to recheck. Apply feedback to the current deliverable immediately. Do not change global memory, the master guide or unrelated projects.

Set scope first. Use one consistent topic for SCOPE, with optional `--collection NAME --placement NAME --element NAME` and `--job ID` for an exception. A literal * covers topics. Quote it in a shell. Use `@@CALL@@ resolve PATH SCOPE --collection NAME --placement NAME --element NAME` before applying feedback. Supply --job only for the matching assignment. An explicit --profile PRIOR_PROJECT may read approved preferences for the same brand. Describe which evidence affected the selection and keep hypotheses separate. If possible_conflicts contains the relevant element, ask which decision applies. Without continuous learning, specify the manager explicitly. Example: for a mug, a visible handle can be essential even if background color is incidental.

Read the local install report at `@@REPORT@@` for available features. Keep client files local unless sharing is explicitly approved. The bundled example uses a sample font, never a default brand.
