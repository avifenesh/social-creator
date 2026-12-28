# Social Creator

Turn a folder of clips, brand references and feedback into an editable Reel, carousel or Facebook post. Seven skills help an agent compare takes, record why it kept a shot, edit the footage and check the finished draft.

[יצירת תוכן עם סוכן AI](https://avifenesh.github.io/social-creator/) · [PDF](docs/social-guide-he.pdf) · [בקשת התקנה להעתקה](prompt-he.txt) · [Setup details](SETUP.md)

## Learning from the work

Give the agent an original and your own final edit. It can measure what changed in the copy, picture, sound or cut. One change is a clue. You decide what becomes a preference.

Ask for a blind review on a new brief. The agent makes the control before recall, then a second version with the same material. The local card hides the order. Answer in chat to reveal the result. See the [Hebrew walkthrough](https://avifenesh.github.io/social-creator/#edits) and [commands and limits](SETUP.md#returned-edits-and-blind-review).

## התקנה בבקשה אחת

פותחים במחשב סוכן עם גישה לקבצים ולהרצת פקודות, למשל Codex, Claude Code או Antigravity. מעתיקים את הבקשה הבאה לשיחה. הסוכן יוריד את הגרסה היציבה האחרונה מ־GitHub ויבדוק אותה עם קובצי דוגמה. אין צורך להוריד קובץ מראש.

```text
התקן או עדכן את Social Creator לסוכן הזה במחשב שלי. פתח את https://github.com/avifenesh/social-creator/releases/latest והורד את הגרסה היציבה האחרונה לתיקייה חדשה. אמת את התג, בדוק את הקבצים ופעל לפי SETUP.md להתקנה מלאה עם --learn auto. הוסף לסוכן כלל קבוע ללמידה מקומית מהבחירות והתיקונים שלי בזמן יצירה ועיצוב. שמור על הקבצים וההגדרות שלי. אל תעלה חומרים, תחבר חשבונות, תשלם או תפרסם. בדוק את שבע המיומנויות, הצג את הכרטיס בעברית ואת סרטון הבדיקה ודווח איזו גרסה הותקנה ומה עובד. הסבר איך לבדוק את הלמידה בשיחה חדשה ואיך להשהות אותה. בדוק גם השוואה בין טיוטה לעריכה שלי וכרטיס בחירה עיוורת עם קובצי דוגמה בפרופיל בדיקה נפרד.
```

[איך הסוכן לומד תוך כדי עבודה](https://avifenesh.github.io/social-creator/#taste) · אחרי ההתקנה אפשר לעבוד כרגיל. הסוכן לומד מבחירות ומתיקונים גם בעיצוב אתר, בעריכת סרטון או בכתיבה. אפשר לבקש ממנו להשהות את הלמידה בכל שלב.

בסיום אמורים להופיע כרטיס בעברית וסרטון שקט של שתי שניות. אם רשימת המיומנויות עוד לא התעדכנה, פתחו שיחה חדשה באותו סוכן. אפשר לבקש התקנה בסיסית באמצעות `--profile core` כדי להתחיל בלי להוריד מודלים.

## Install with one prompt

Paste this into a desktop agent that can download files and run local commands. The agent handles setup. A browser-only chat cannot install software on your computer.

```text
Install or update Social Creator for this agent. Resolve the latest stable release at https://github.com/avifenesh/social-creator/releases/latest and download its source to a new folder. Verify the tag, inspect the files and follow SETUP.md for a full installation with --learn auto. Add a standing rule for this agent to learn locally from my choices and corrections during design and creative work. Preserve existing files and settings. Do not upload material, connect accounts, spend money or publish. Verify the seven skills, show the Hebrew card and sample video, and report the version and checks. Explain how to test learning in a new session and pause it. Also verify an edit comparison and a blind review card with sample files in an isolated test profile.
```

The prompt enables local creative memory across ordinary design, writing and editing conversations. The agent consults prior choices and records short feedback, even when another skill is in use. No background recorder runs. Use separate OS accounts for separate people. [Controls and storage](SETUP.md#continuous-learning).

The setup writes to your user account. It renders a Hebrew card and a silent two-second video, imports both and checks a sample edit. Ask to see the installation report if any component is missing. A fresh chat may be needed for skill discovery.

| Profile | Included |
| --- | --- |
| Full, the default | All seven skills and the core tools, plus local speech recognition, speaker detection, OCR, masks, audio processing, generation and Blender tools where supported. |
| Core | All seven skills, project history, clip selection, FFmpeg, editable layouts, motion and captions from supplied text. Ask for `--profile core`. |

The full profile downloads about 5.6 GB of model files. A full Apple Silicon install used about 9 GB in the installation directory, plus caches. Windows, macOS and Linux package availability varies by processor and OS. The installer records missing components. Connected media services depend on the user's account. Installation needs internet access and does not connect social accounts or publish content.

## First project

> Use $social-creator on the clips I shared. Compare the opening takes, use the first reference for pacing and the second for type, and show the exact source ranges you kept. Deliver a vertical draft, a cover and a caption. Keep the originals and flag anything that needs approval.

| Skill | Purpose |
| --- | --- |
| `social-creator` | Plan a job and route it through the relevant skills. |
| `social-taste` | Separate confirmed brand preferences, observations and one-off feedback. |
| `social-selects` | Compare takes and keep a record of timecodes and choices. |
| `social-design` | Lay out posts, covers, Stories and carousels, including right-to-left text. |
| `social-reel` | Cut video, edit sound, time captions and keep a clean master. |
| `social-review` | Review the draft and check changes against the last version. |
| `social-tools` | Find the media commands and check the installed runtime. |

## Work from a shoot

Start a new session with `$social-creator` in Codex or `/social-creator` in Claude Code or AGY. Ask for two openings from the same shoot. Keep the rest of the edit identical. Choose one after viewing the private comparison. Give the agent a specific revision and ask to see what changed in the picture, timing, captions and sound.

The [draft handoff](app/skills/social-review/references/delivery.md) checks the tracked inputs again and copies only the named files into a new local folder. The private project keeps the editable work, decisions and history. [Supplied results](app/skills/social-creator/references/results.md) can inform a later cut. No publishing account is connected. See [update and recovery](SETUP.md#update-or-recover-an-installation) for repeat installations.

Keep client projects separate and use only authorized material. [SETUP.md](SETUP.md) covers supported hosts, command lines, installation paths, checks and recovery. The bundled [FFmpeg skill scripts](app/vendor/ffmpeg-skill/LICENSE) and [IBM Plex font](app/fonts/Plex-LICENSE.txt) retain their licenses.
