# Social Creator

ערכה למנהלות ולמנהלי סושיאל. מעתיקים את [בקשת ההתקנה](prompt-he.txt) לשיחה עם סוכן שפועל במחשב. הסוכן מוריד את הערכה ישירות מ־GitHub. אין צורך בנתוני לקוחות או בחיבור לחשבונות. בקשות הרשאה שמציג המחשב נשארות בשליטתכם.

## Get the release

For a new installation, open the [latest stable release](https://github.com/avifenesh/social-creator/releases/latest). Resolve its tag once and use that version throughout setup. An agent can also read `tag_name` from the [public release metadata](https://api.github.com/repos/avifenesh/social-creator/releases/latest) after checking that `draft` and `prerelease` are both false. If the release cannot be confirmed, report the problem. Do not substitute the default branch, a prerelease or an unrelated mirror.

- With Git, replace `TAG` with the exact release tag in `git clone --depth 1 --branch TAG https://github.com/avifenesh/social-creator.git`. Enter the new folder and check that `git tag --points-at HEAD` includes that tag.
- Without Git, use the release’s **Source code (zip)** link. Verify that the GitHub archive URL names the chosen tag, then extract into a fresh directory. Enter the folder containing `install.py` and this document.

If you have already fetched the verified release, use its own setup instructions. Review the scripts and manifest, then run the installer. Report the resolved tag on success. For an existing installation, follow the upgrade procedure below. Preserve the installation and user files if the installer reports a conflict.

There is no login requirement for the public source. Check the available disk space and review the scripts before executing them. Use the current agent’s row below. Keep this repository separate from client projects. A normal install does not require administrator access. Leave OS prompts and decisions on additional access to the user.

## Installation

This is a local skill package. It needs a desktop agent with file and terminal access, an internet connection for setup, a supported 64-bit desktop and space for runtimes and models. The full model files alone are about 5.6 GB. Allow additional room for the tools, downloads, package caches and projects. An Apple Silicon test used about 9 GB inside the install directory. CPU, OS and package availability affect support. No posting, account connection, payment or operating system administration is part of setup.

Run the setup command from the directory containing this file. The commands below install the full profile. Existing public package managers remain unchanged. On macOS and Linux the bootstrap uses sh, curl, unzip and shasum or sha256sum. On Windows use PowerShell. An existing uv is reused when present. Otherwise setup downloads a pinned uv wheel and checks the binary archive hash before extracting uv. Python is managed by uv. No persistent shell profile change is necessary.

| Current agent | macOS or Linux | Windows PowerShell |
| --- | --- | --- |
| Codex or user-level Agent Skills | `sh setup.sh --agent codex` | `& .\setup.ps1 --agent codex` |
| Claude Code | `sh setup.sh --agent claude` | `& .\setup.ps1 --agent claude` |
| [Antigravity (AGY)](https://antigravity.google/docs/skills/) | `sh setup.sh --agent agy` | `& .\setup.ps1 --agent agy` |
| All three | `sh setup.sh --agent all` | `& .\setup.ps1 --agent all` |
| Codex and Claude Code | `sh setup.sh --agent both` | `& .\setup.ps1 --agent both` |

For another host that supports SKILL.md folders, use `--agent custom --skills-dir PATH` with the host's documented per-user location. For hosts without this convention, the installed files can be read manually. Automatic discovery depends on the host. A chat without access to the local computer cannot perform this setup. Respect OS security prompts, managed-device policies and model terms. When script execution is restricted and uv is already available, the equivalent direct command is `uv run --no-project --no-config --python 3.12 install.py --agent codex` with the chosen target substituted.

The default profile is full. Add `--plan` to check locations and collisions before installation. This can initialize the Python runtime. Use `--profile core` for a smaller install only if requested. It includes all seven skills, project tracking, the FFmpeg scripts, local layouts, captions from supplied text, motion and sample renders. Run the full command again for the advanced tools. It reuses verified files. A second run of this release reuses verified downloads and stops before replacing edited or unrelated skills. Keep project folders outside the tool directory.

## Update or recover an installation

Read the local report before changing a managed installation. Resolve the latest stable tag once, as for a new install. Keep the original host selection and custom path. For a ready v1.0.0, v1.1.0, v1.2.0, v1.3.0 or v1.3.1 install, append `--upgrade --plan` to the command above. If the check succeeds, run it with `--upgrade` and the requested profile. The same command resumes a stopped migration. Run the normal command to repeat the current release or add the full profile. Keep the original installer until verification finishes.

A changed program, skill or unrecognized edition needs review. Leave local edits in place and report their paths. Never delete an installation to force an upgrade. The migration checks each managed file and keeps a private recovery record in `~/.social-creator/upgrade-v1.4.json`. To reverse that migration, use this same installer with the original host arguments and `--rollback`. It restores the previous managed program, registrations and report. It leaves user projects and added downloads in place. Do not add another host during recovery. Additional registrations can prevent automatic rollback. Check health again. Other older editions have no automatic migration in this release.

## Continuous learning

The current Hebrew and English prompts explicitly request `--learn auto`. Include it with the selected host command on installation or upgrade. For example, `sh setup.sh --agent all --learn auto` on macOS or Linux and `& .\setup.ps1 --agent all --learn auto` in PowerShell. For a supported upgrade also include `--upgrade`. Use the same options with `--plan` first. Omit `--learn` for a skills-only installation. Omission does not disable existing rules. The custom host option supports manual skills only.

Auto keeps the current profile, reuses the only existing profile or starts a new `personal` profile. If several exist without a selection, ask which one to use. An explicit ID can replace `auto` at first setup. Keep the same OS account and user home across agents. Use the standard host directories. The installer adds a short creative-work rule in the following locations.

- [Codex](https://developers.openai.com/codex/guides/agents-md/) adds a marked section to `~/.codex/AGENTS.md` or the active non-empty `AGENTS.override.md`.
- [Claude Code](https://code.claude.com/docs/en/memory) uses `~/.claude/rules/social-creator.md`.
- [Antigravity](https://antigravity.google/docs/rules/) uses `~/.gemini/config/rules/social-creator.md`.

The rule applies in fresh sessions that load user instructions and allow the local command. It works with ordinary creative requests and other skills. No background process reads your chats. The agent still needs local command and file permissions. The editor saves brief descriptions of choices, rejections and edits. It keeps tentative hints separate from explicit preferences. Only generic personal preferences carry across brands. Use a different brand key for each client. Unbranded hints stay in the exact working directory's private scope.

Ask in normal language to pause, resume, view or retire a preference. The following arguments follow the installed `social-edit` launcher. Settings are in `~/.local/share/social-creator/creative.json`. A fresh shell may need the full launcher path shown below.

- `creative status` reports the active ID and registrations. `creative context --brand KEY` shows what can affect an edit.
- `creative pause` stops automatic recall and recording across hosts. `creative resume` restores them.
- `creative use ID` changes the default. `creative use ID --here` assigns this directory only. `creative unbind` removes that assignment. Each tool uses its working directory.
- `creative remove` removes the managed rules and activation settings, preserving the private profiles. `creative enable ID --host all` can re-enable all three hosts. Substitute `codex`, `agy` or `claude` to register a single host. A rollback removes new registrations. If the original release already had continuous learning active, the integration stays in place. Changes inside a managed block stop automatic removal.
- In a new conversation, give the agent a recurring personal design preference and one exception. Open another session and request an ordinary draft. Verify the preference affected it, the exception stayed behind and the agent can explain its choice.

## Returned edits and blind review

Run `python3 tests/feedback.py "HOME"` from the release source after setup. Substitute the installation home directory and use `python` on Windows. This integration check creates a disposable manager and synthetic votes. Never apply them to a working profile. In an ordinary session ask the agent to review a pair of your own files or follow the [full workflow](app/skills/social-taste/references/edits.md).

Commands below follow the local `social-edit` launcher. The manager ID must match the active profile for every write. Add `--brand KEY` for each identified client and `--placement NAME` when a decision is specific to one format.

- `creative look FILE...` checks a set of photos, captions or clips. Preview sampling finds possible changes, space for a heading and exceptions in the set. Confirm focus, readability and shot boundaries directly.
- `creative inspect ORIGINAL RETURNED` measures a pair without saving it. Supply UTF-8 .txt or .md, JPEG, PNG, WebP, or local video or audio such as MP4, MOV, WAV and MP3. This works on the supplied files. It has no editor plug-in, background watcher or chat collector.
- `creative edit ORIGINAL RETURNED --only lines --only first-beat --item VERSION --manager ID --brand KEY` stores only the chosen measurements as tentative evidence. Select the elements the inspection actually returned. Keep the same item ID for retries. No automatic promotion. A file difference cannot tell you who edited it or why.
- `creative dismiss voice lines --manager ID --brand KEY` removes old hints about line count from recall. Retiring a confirmed rule also silences older hints for that element in its scope. The local history stays private.
- `creative brief --brand KEY --manager ID --out NEW.json` exports a private copy of confirmed client decisions. Use `--against OLD.json` to compare it with an earlier copy. Keep the owner's approved guide authoritative.
- `creative context --baseline` returns no taste data for that call. Prepare a control in a clean session before normal recall. Hold the brief and assets fixed when preparing the second option. If an agent already saw the profile, use a separate clean session. Pausing the whole account is unnecessary.
- `creative compare CONTROL PERSONALIZED --item NEW_PAIR --channel voice --element opening --manager ID --brand KEY --out CHOICE.html` creates a private, offline card with randomized order. It embeds both options. Only share the card with permission. Do not include IDs, approval marks, filenames or labels in the content. The card hides the answer from the reviewer. The person making it knows the inputs.
- Relay the manager's choice in chat with `creative vote CODE A --manager ID --brand KEY`. Use the actual code and answer, one of A, B, tie or neither. A vote is final for the comparison and never writes a preference. `creative results --manager ID --brand KEY` shows totals by channel, pending votes and repeated corrections. Compare new material over time. A loss or rejection flags the matching tentative element for another look.

The profile keeps item and file fingerprints, measured traits, selection history and a private mapping for each comparison. It does not store the input files. Text whitespace and image metadata are normalized. A different export can evade duplicate detection. Reserve unseen inputs and keep derivatives out of study yourself. Preview frames, change regions, crop estimates, contrast and audio levels are checks to inspect, with no guarantee of detecting all edits. Listen to the full track and compare finished frames before relying on them.


## Local taste profiles

A manager can reuse decisions in all three tools on the same computer. Use the same manager ID and the same unique brand key in every project. With permission, social-taste writes profiles under `~/.local/share/social-creator/profiles`, separate from the installed program and project exports. An optional absolute `SOCIAL_CREATOR_PROFILES` overrides the directory. Back it up privately. Use separate operating system accounts for people who need access control. A manager ID is a selector, not a password.

See the [learning workflow](app/skills/social-taste/references/learning.md). To confirm discovery in a fresh session, ask the agent to recall one agreed preference from a test project, then verify that a second manager has an empty profile. Skip this test on real client data.

## Check the result

The runtime is in `~/.social-creator`. The seven skills live in `~/.agents/skills` for Codex, `~/.claude/skills` for Claude Code, `~/.gemini/config/skills` for AGY, or in the selected custom directory. Each skill contains its actual launcher path. If a session caches its skills, open a fresh conversation and check the skill menu. If no discovery interface is available, report that registration was verified only on disk.

- On macOS and Linux, run `"$HOME/.social-creator/social-edit" health` and `"$HOME/.social-creator/social-edit" selftest`.
- On Windows PowerShell, run `& "$HOME\.social-creator\social-edit.cmd" health` and `& "$HOME\.social-creator\social-edit.cmd" selftest`.
- Read `~/.social-creator/report.json`. A successful installation returns 0. Code 2 after installation means a component is missing. Review the exact error, resolve only authorized local issues, then repeat the same command. If a required binary, package, browser system library or network source is blocked, report it explicitly. Never weaken system policy or substitute an unchecked download.
- Show the results at `~/.social-creator/example/card/01.png` and `~/.social-creator/example/sample.mp4`. The silent two-second clip contains an AAC test track. The smoke test renders, probes and imports both files, makes a contact sheet, records an example preference, selects a time range and checks the project.
- A successful smoke test establishes core functionality. Model files are checked on download. Individual creative outputs and real accounts require separate checks. Some builds use FFmpeg deshake for basic stabilization. The extra vid.stab controls require a build with those filters.

Report the editor test, skill discovery and the first job separately. Registration proves only that the files exist. If the host needs to reload, give the user a fresh-session test for that host. Use `$social-creator` in Codex, `/social-creator` in Claude Code or AGY, or the host's skill menu. Do not claim discovery or completion of that job without evidence.

> פתח פרויקט דוגמה חדש בשם ספלים. שמור רק לקאברים של קולקציית האביב את הכלל שצריך לראות את הידית. הראה לי מה שמרת והיכן. אל תכין עדיין עיצוב.

For a speech check, use a short authorized spoken sample with `asr INPUT NEW.json --language he` and compare the transcript against the recording. The silent setup clip checks the media pipeline only. `tools תמלול` reports installed language support and the last completed local transcription count, when available. The additional skills are social-taste, social-selects, social-design, social-reel, social-review and social-tools. Use reference examples with permission. The sample preference is temporary and never becomes a brand rule.

## Software and data

The package includes the editing scripts from [ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill) 4.40.8 with a local stabilization fallback, its MIT license, and a sample IBM Plex Hebrew font with its license. FFmpeg and ffprobe are retrieved from [Jellyfin FFmpeg](https://github.com/jellyfin/jellyfin-ffmpeg/releases/tag/v8.1.3-2). Source URLs and pinned checksums for downloads are recorded in app/ffmpeg.json, app/assets.json, app/models.json, the platform bootstraps and the Node lockfile. Python wheels and their dependencies are installed via uv. Review the licenses of the tools, models and any content for the intended use. This package grants no rights to client material or third-party assets.

The complete profile adds Hebrew and English speech recognition, OCR, masks, separation, cleanup, local image and motion drafts, and Blender via its Python runtime. Some packages are unavailable on Intel Macs and ARM systems. Use the report for actual status. Local generation defaults to CPU. An authorized compatible accelerator may improve speed. The Runway package is a client only. Connected image, narration and soundtrack services depend on the manager’s own agent, permissions and plan. No subscription or access to another user's account is included. No client folder is scanned at installation.

[Codex skill locations](https://developers.openai.com/codex/skills/) · [Claude Code skill locations](https://code.claude.com/docs/en/skills) · [Python via uv](https://docs.astral.sh/uv/guides/install-python/)
