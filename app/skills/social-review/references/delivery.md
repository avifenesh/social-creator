# Review a private draft

Use `@@SET@@` for this host. Commands below follow `@@CALL@@`. PATH is an existing project. Supply a new output directory for every version. Keep licensed footage outside exports. Only work with trusted local layouts.

1. Check the actual brief, written permission and exact placement. On ingest use repeatable `--for-destination ig-native` to limit use where appropriate. Match the actual request and evidence. Register auxiliary files with `ingest PATH FILE --document --use cleared --evidence REASON`. Never mark a file cleared without evidence. Maintain creator, previous distribution, reference-only status and separate music, voice and paid-use limits in sources.json. Do not infer authorization from file access.
2. Use `preflight PATH` for source issues. Only `build`, `design` and `jpeg` create tracked media for delivery. Inspect contact sheets, actual cuts, dialogue and speaker attribution. A file's digest verifies its identity, not its license. If a file is missing or restricted, ask for an approved substitute. A text-only draft may use original copy without media. The private `package PATH EXISTING_FOLDER` command inventories files. It never prepares a client folder.
3. Record any allowed edits in the brief before rendering. Save `remember PATH V1 --reviewer NAME --decision pending --note "timing fixed"` for a private version including local files. Use changes or accepted only if that decision was actually given. Preserve relink instructions to original media and list unsupported timeline effects. Use `reopen PATH V1 NEW_PROJECT`, reconnect originals, verify hashes and re-render to new filenames to renew tracking. Move older exports to private reference storage first. No approvals transfer. Never copy private records into the client folder.
4. `compare PATH exports/old.mp4 exports/new.mp4 --picture 2-4@20,300,900,240 --sound none --cues old.srt new.srt` checks an allowed title area during seconds 2 through 4, unchanged sound and cue timing. Supply actual spans. Omit --cues for edits without cue files. Omitted picture and sound flags mean no change. Repeat flags for multiple intervals. Also inspect unchanged slides and translated copy. A threshold check does not establish speech quality or accuracy.
5. Use `destination PATH ROUTE FILE` with an actual filesystem path. Routes are ig-native, fb-native, ig-api, fb-page-api (Page Reels) or paid. Review manual checks in the composer with the manager. Confirm sticker placement, price, subtitles, crop, language, disclosure and account eligibility. Never reuse a paid ad specification as a universal organic rule. Keep PNG masters. Use `jpeg PATH exports/cards/01.png exports/01.jpg` if an API needs a JPEG. Review the actual derivative and first-card crop.
6. Create a private JSON plan in PATH. Filenames below are relative to exports. Use unique filenames with ordered numeric prefixes. Supply one description per slide, based on what its final pixels communicate. The plan names every role to be copied. Keep source documents, working notes, model prompts and approvals outside the list.

```json
{"route":"ig-native","kind":"carousel","files":[
  {"role":"slide","path":"cards/01.png"},{"role":"alt","path":"01-alt.txt"},
  {"role":"slide","path":"cards/02.png"},{"role":"alt","path":"02-alt.txt"},
  {"role":"copy","path":"post.txt"}
]}
```

A reel needs reel, cover, copy, captions. A photo needs image, copy, alt. Original text on fb-native needs copy. Add `"evidence":["source-id"]` and `"facts":[{"source":"source-id","value":"159","uses":["post.txt","01.png"]}]` for material facts. A cited reference is checked for use and file changes. Its inclusion in the cut still needs a kept selection. Recheck every listed visual and spoken line yourself. The tool checks exact text in copy, descriptions and supplied cues. Record uncertainties.

Run `review PATH delivery.json --reviewer NAME --note "what was checked"` after the checks. This records a private quality review, never customer approval. Then `deliver PATH delivery.json NEW_FOLDER` creates the draft from the same verified files. Do not send or publish. Describe unverified steps, include a private editable folder separately, and stop.
