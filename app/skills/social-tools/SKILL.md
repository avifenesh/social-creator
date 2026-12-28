---
name: social-tools
description: Run local media analysis, rendering, image, sound and video tools or check the local social editing setup. בדיקת כלי עריכה.
---

# Social production tools

Set `@@SET@@`. Use `@@CALL@@ tools KEYWORD` for an on-demand list of relevant capabilities and checks. The family.action labels describe jobs, not shell commands. The agent makes editorial decisions. Use the commands below as needed. No account access, publishing, or external upload is configured here.

| Job | Arguments after @@CALL@@ |
| --- | --- |
| Find subject and type candidates | `creative look FILE...` |
| Measure a returned edit | `creative inspect BEFORE AFTER` |
| Compare alternatives anonymously | Follow [the review workflow](../social-taste/references/edits.md) |
| Get the FFmpeg machine check | `doctor --json` |
| Editable sequence in Blender | `sequence edit.fcpxml NEW.blend` for straight cuts from ff render at an integer frame rate with matching audio and video sources. Reopens and checks source links and exact frame ranges. |
| Check the broader runtime | `health` |
| Call any of the 42 local FFmpeg commands | `ff cut --help`, `ff render --help`, `ff verify CLIP --duration 3` |
| Optional FFmpeg stdio server, 12 defaults or 41 with FFMPEG_SKILL_MCP_FULL=1. The 42nd CLI script, crop, aliases fit. | `mcp` |
| Transcript with word timings | `asr FILE NEW.json --language he` or `en` |
| Speaker segments | `diarize FILE NEW.json` with optional `--speakers 2` |
| Cutout or basic noise reduction and enlargement | `cutout IN NEW.png` or `restore IN NEW.png` |
| Track an object or make per-frame masks | `follow CLIP NEW.json --box LEFT TOP RIGHT BOTTOM --frames N` or `track CLIP NEW_DIR --box LEFT TOP RIGHT BOTTOM --frames N` |
| Moving redaction | `mask SHOT REVIEWED_BOXES.json NEW.mp4 --expand PIXELS` also accepts a SAM masks folder. It requires one verified mask per frame of a short, constant frame rate SDR shot. The output is silent. Reattach reviewed audio with ff audio --replace. |
| Offline fallback if the host lacks image creation or editing | `illustrate "description" NEW.png` or `retouch INPUT WHITE_ON_BLACK_MASK NEW.png`. The latter interpolates nearby pixels for a small repair. Review edges and compare to the original. |
| Speech cleaning | `enhance -o NEW_DIR WAV` |
| Voice and instrumental stems | `separate INPUT --output_dir NEW_DIR` |
| Layouts | `cards FILE.html NEW_DIR WIDTH HEIGHT` renders each data-card. `capture` saves the initial viewport. Local trusted HTML only. |
| Motion | `motion FILE.html NEW_DIR WIDTH HEIGHT SECONDS FPS` injects GSAP, calls optional initMotion(), then window.seek(seconds) for each frame. Use `ff sequence --dir NEW_DIR --pattern %06d.png --fps FPS -o OUT.mp4`. |
| Local generative video drafts | `generate "description" NEW_DIR --seed 8` uses the cached four-step AnimateDiff model. Review every frame. This is a sketch, not real evidence. |
| Node, Python and Blender | `node SCRIPT.cjs` with require('sharp'), require('playwright'), require('gsap') or require('remotion'). `python SCRIPT.py` uses the media environment. `blender SCRIPT.py` uses bpy. |
| HyperFrames | `hf render DIR --no-browser-gpu --output OUTPUT.mp4` for a local HTML composition. |
| OCR | `ocr IMAGE` for Hebrew and English. Check digits manually. |

Use the host's image generation and masked editing tools for new photos or targeted retouching where authorized. Keep precise typography in HTML. For narration use a supplied recording, the host speech tool with an authorized voice, or the Mac's installed `say` voices for scratch timing. Sound provides original music and effects where connected. If unavailable, use cleared supplied assets. Paid Runway calls require separate billing approval and an authenticated provider. Local draft generation works offline without it.

Respect the owner’s GPU and download policies. Local generation uses CPU by default. For a compatible accelerator set SOCIAL_DEVICE to mps or cuda only after checking access and capacity. Check health and the install report for optional components. The bundled FFmpeg uses the deshake filter when vid.stab is absent. Use ff stabilize INPUT -o NEW.mp4 for that fallback. Start with a short shot for segmentation. The tracker uses source pixels and keeps the requested frames in memory. Verify masks around cuts, occlusions and moving edges. Use the timestamped frame data to place overlays, crops or blurs. A tracking file alone does not redact a video.

For project actions see `@@CALL@@ --help` and the neighboring social-creator, social-taste, social-selects, social-design, social-reel and social-review skills. The original brand, sound and image tools remain specific to each host and account.

The bilingual catalogue is descriptive. Try `@@CALL@@ tools תמלול` or tools transcribe. Confirm the installed profile and last sample before promising an operation. Supplied cues work independently of ASR. If a model is unavailable, offer supplied captions. Do not describe an import or model download as a successful transcription. Before delivery use social-review.

For private learning use social-taste. Its study, signature, profile, preference, predict and score commands use one local profile per manager and brand. Keep the profile outside exports.

Read the local install report at `@@REPORT@@` for available features. Keep client files local unless sharing is explicitly approved. The bundled example uses a sample font, never a default brand.
