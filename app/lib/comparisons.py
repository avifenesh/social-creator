"""Anonymous local comparison cards. Only the private profile holds the key."""

import base64
import html
import io
import os
import secrets
import tempfile
from pathlib import Path

from manager import check, item_id


def setup(db):
    db.execute("""CREATE TABLE IF NOT EXISTS creative_files (
        digest TEXT PRIMARY KEY, purpose TEXT NOT NULL, item TEXT NOT NULL)""")
    db.execute("""CREATE TABLE IF NOT EXISTS creative_pairs (
        code TEXT PRIMARY KEY, namespace TEXT, item TEXT UNIQUE, channel TEXT,
        element TEXT, placement TEXT, personal TEXT, version TEXT, decision TEXT,
        recorded TEXT DEFAULT CURRENT_TIMESTAMP)""")


def has(db, table):
    return (
        db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)
        ).fetchone()
        is not None
    )


def reserved(db, source):
    return (
        has(db, "creative_pairs")
        and db.execute(
            "SELECT 1 FROM creative_pairs WHERE item=?", (item_id(source),)
        ).fetchone()
        is not None
    )


def testable(db, source):
    for table in ("trials", "samples"):
        check(
            not db.execute(
                f"SELECT 1 FROM {table} WHERE source=?", (source,)
            ).fetchone(),
            "Use unseen material",
        )
    if has(db, "creative_notes"):
        check(
            not db.execute(
                "SELECT 1 FROM creative_notes WHERE item=?", (item_id(source),)
            ).fetchone(),
            "Use unseen material",
        )
    check(not reserved(db, source), "Use a new held-out pair")


def lock_files(db, files, purpose, item):
    import edit_lens as lens

    setup(db)
    ids = [lens.fingerprint(f) for f in files]
    check(len(set(ids)) == len(ids), "Both versions are identical")
    for digest in ids:
        old = db.execute(
            "SELECT purpose FROM creative_files WHERE digest=?", (digest,)
        ).fetchone()
        check(
            not old or old[0] == purpose == "edit",
            "Keep study edits and blind material separate",
        )
        db.execute(
            "INSERT OR IGNORE INTO creative_files VALUES (?,?,?)",
            (digest, purpose, item_id(item)),
        )
    return ids


def preview(path, typ):
    import edit_lens as lens

    if typ == "text":
        return '<p dir="auto">' + html.escape(lens.caption(path)) + "</p>"
    if typ == "image":
        buf = io.BytesIO()
        im = lens.photo(path)
        im.info.clear()
        im.save(buf, format="PNG")
        payload = buf.getvalue()
        tag, mime = "img", "image/png"
    else:
        lens.timeline(path)
        opts = ["-map_metadata", "-1", "-map_chapters", "-1", "-sn", "-dn"]
        # The muxer needs a seekable file to finalize the duration and seek table.
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / (
                "preview.mp4" if typ == "video" else "preview.flac"
            )
            if typ == "video":
                lens.media(
                    path,
                    *opts,
                    "-map",
                    "0:V:0",
                    "-map",
                    "0:a:0?",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "16",
                    "-threads",
                    "2",
                    "-preset",
                    "veryfast",
                    "-pix_fmt",
                    "yuv420p",
                    "-vf",
                    "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                    "-c:a",
                    "aac",
                    "-movflags",
                    "+faststart",
                    "-f",
                    "mp4",
                    str(output),
                )
                tag, mime = "video", "video/mp4"
            else:
                lens.media(
                    path,
                    *opts,
                    "-map",
                    "0:a:0",
                    "-c:a",
                    "flac",
                    "-f",
                    "flac",
                    str(output),
                )
                tag, mime = "audio", "audio/flac"
            payload = output.read_bytes()
    data = base64.b64encode(payload).decode("ascii")
    src = f"data:{mime};base64,{data}"
    if tag == "img":
        return f'<img alt="" src="{src}">'
    return f'<{tag} controls playsinline preload="metadata" src="{src}"></{tag}>'


def write_new(path, body):
    with open(
        path,
        "x",
        encoding="utf-8",
        opener=lambda name, flags: os.open(name, flags, 0o600),
    ) as f:
        f.write(body)


def compare(db, ns, args, version):
    import edit_lens as lens

    source = args.item.strip()
    testable(db, source)
    typ = lens.kind(args.baseline)
    check(
        typ == lens.kind(args.personalized), "Use the same medium for both candidates"
    )
    check(args.out.suffix.lower() == ".html", "Choose a new local .html file")
    allowed = {
        "text": ["voice", "idea"],
        "image": ["visual", "idea"],
        "video": ["visual", "idea", "voice", "sound"],
        "audio": ["sound", "voice"],
    }
    check(args.channel in allowed[typ], "Choose a channel present in these files")
    paths = [args.baseline, args.personalized]
    digests = lock_files(db, paths, "blind", source)
    if secrets.randbelow(2):
        paths.reverse()
    code = secrets.token_hex(6)
    slots = [preview(p, typ) for p in paths]
    check(slots[0] != slots[1], "These previews are identical")
    check(
        sorted(digests) == sorted(lens.fingerprint(p) for p in paths),
        "Input changed during comparison",
    )
    db.execute(
        """INSERT INTO creative_pairs(code,namespace,item,channel,element,placement,personal,version)
        VALUES(?,?,?,?,?,?,?,?)""",
        (
            code,
            ns,
            item_id(source),
            args.channel,
            args.element,
            args.placement,
            "AB"[paths.index(args.personalized)],
            version,
        ),
    )
    page = Path(__file__).with_name("comparison.html").read_text(encoding="utf-8")
    # Interpolate once so user text can never become a template instruction.
    write_new(
        args.out,
        page.replace("PAIR_CODE", code).replace(
            "CANDIDATES",
            "".join(
                f'<section aria-label="{label}"><h2>{label}</h2>{slot}</section>'
                for label, slot in zip("AB", slots)
            ),
        ),
    )
    return {
        "comparison": code,
        "card": str(args.out.resolve()),
        "channel": args.channel,
        "status": "waiting for a real choice",
        "instructions": "Show only the anonymous card. Accept A, B, tie or neither. No vote is a preference rule.",
    }


def vote(db, ns, args):
    setup(db)
    pair = db.execute(
        "SELECT * FROM creative_pairs WHERE code=? AND namespace=?", (args.code, ns)
    ).fetchone()
    check(
        pair and pair["decision"] is None,
        "Unknown or already answered comparison in this scope",
    )
    outcome = args.choice
    if outcome in ("A", "B"):
        outcome = "personalized" if outcome == pair["personal"] else "baseline"
    db.execute(
        "UPDATE creative_pairs SET decision=? WHERE code=?", (outcome, args.code)
    )
    return {
        "comparison": args.code,
        "selected": outcome,
        "personalized": pair["personal"],
        "channel": pair["channel"],
        "element": pair["element"],
        "snapshot": pair["version"],
        "rule_added": False,
    }


def results(db, ns, placement):
    totals = {}
    pending = []
    if has(db, "creative_pairs"):
        for row in db.execute(
            "SELECT * FROM creative_pairs WHERE namespace=? AND (?='' OR placement=?) ORDER BY rowid",
            (ns, placement, placement),
        ):
            if not row["decision"]:
                pending.append(
                    {
                        "comparison": row["code"],
                        "channel": row["channel"],
                        "element": row["element"],
                    }
                )
                continue
            counts = totals.setdefault(
                row["channel"],
                {"personalized": 0, "baseline": 0, "tie": 0, "neither": 0, "total": 0},
            )
            counts[row["decision"]] += 1
            counts["total"] += 1
    return {
        "completed_by_channel": totals,
        "pending": pending,
        "limits": "Descriptive counts only. Keep brief and assets fixed. Review repeated corrections and cross-client mistakes separately.",
    }
