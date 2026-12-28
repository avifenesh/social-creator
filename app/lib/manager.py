"""Private, opt-in creative profiles shared by local editor installations."""

import csv
import datetime as dt
import hashlib
import json
import os
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

from project import data, emit

CHANNELS = ("visual", "voice", "idea", "sound")
SIGNALS = ("approved", "rejected", "published", "saved", "liked", "own", "revision")
REPEAT = 8


def check(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    check(isinstance(value, str) and value.strip(), "Expected nonempty text")
    return value.strip()


def load(path):
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))
    else:
        rows = data(path)
    check(
        isinstance(rows, list) and rows and all(isinstance(r, dict) for r in rows),
        "Supply a JSON list or CSV table with one record per row",
    )
    return rows


def database(manager, *, readonly):
    check(
        re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", manager),
        "Choose a stable lowercase manager ID",
    )
    vault = Path(
        os.environ.get(
            "SOCIAL_CREATOR_PROFILES",
            Path.home() / ".local/share/social-creator/profiles",
        )
    )
    check(vault.is_absolute(), "Choose an absolute private profile directory")
    path = vault / ("manager-" + manager + ".sqlite3")
    check(
        not vault.is_symlink() and not path.is_symlink(),
        "Use a private profile directory",
    )
    if readonly and path.exists():
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        return db
    if readonly:
        db = sqlite3.connect(":memory:")
    else:
        vault.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not path.exists():
            path.touch(mode=0o600, exist_ok=True)
        db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS samples (
            brand TEXT, source TEXT, signal TEXT, channel TEXT, feature TEXT, detail TEXT,
            PRIMARY KEY (brand, source, signal, channel, feature));
        CREATE TABLE IF NOT EXISTS revisions (
            id INTEGER PRIMARY KEY, brand TEXT, scope TEXT, element TEXT, placement TEXT,
            observation TEXT, reason TEXT, retired INTEGER, recorded TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS trials (
            brand TEXT, source TEXT, batch INTEGER, PRIMARY KEY (brand, source));
        CREATE INDEX IF NOT EXISTS studied_source ON samples(source);
        CREATE INDEX IF NOT EXISTS tested_source ON trials(source);
        CREATE TABLE IF NOT EXISTS checks (
            id INTEGER PRIMARY KEY, brand TEXT, version TEXT, predictions TEXT, result TEXT,
            recorded TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    db.execute("BEGIN IMMEDIATE")
    return db


def study(db, brand, args):
    from comparisons import reserved

    added = 0
    for r in load(args.file):
        check(
            set(r)
            <= {
                "id",
                "signal",
                "channel",
                "placement",
                "feature",
                "value",
                "date",
                "inspected",
                "note",
                "occasion",
                "collection",
                "language",
            },
            "Unknown evidence column. Check the study schema.",
        )
        source, signal, channel, feature = (
            text(r[k]) for k in ("id", "signal", "channel", "feature")
        )
        check(signal in SIGNALS and channel in CHANNELS, "Unknown signal or channel")
        check(
            str(r["inspected"]).lower() == "true", "Inspect the actual material first"
        )
        if r.get("occasion") in (None, ""):
            r["occasion"] = "work"
        check(
            r.get("occasion", "work") in ("work", "personal", "life-event"),
            "Unknown occasion",
        )
        for k in ("date", "note", "collection", "language"):
            if k in r:
                check(isinstance(r[k], str), "Expected text for " + k)
                if not r[k].strip():
                    del r[k]
        r.update(
            id=source, signal=signal, channel=channel, feature=feature, inspected=True
        )
        if r.get("date"):
            r["date"] = dt.date.fromisoformat(r["date"]).isoformat()
        for key in ("value", "placement"):
            r[key] = text(r[key])
        check(
            not db.execute("SELECT 1 FROM trials WHERE source=?", (source,)).fetchone(),
            "Reserved for a blind check",
        )
        check(not reserved(db, source), "Reserved for a blind comparison")
        key = (brand, source, signal, channel, feature)
        detail = json.dumps(r, ensure_ascii=False, sort_keys=True)
        prior = db.execute(
            "SELECT detail FROM samples WHERE brand=? AND source=? AND signal=? AND channel=? AND feature=?",
            key,
        ).fetchone()
        if prior:
            check(
                prior[0] == detail,
                "Conflicting duplicate. Check the original or use a distinct revision ID.",
            )
            continue
        db.execute("INSERT INTO samples VALUES(?,?,?,?,?,?)", (*key, detail))
        added += 1
    return {"added": added}


def patterns(db, brand, evidence):
    groups = defaultdict(list)
    fields = (
        "channel",
        "placement",
        "feature",
        "value",
        "occasion",
        "language",
        "collection",
    )
    for row in db.execute(
        "SELECT detail FROM samples WHERE brand=? ORDER BY source", (brand,)
    ):
        r = json.loads(row[0])
        r.setdefault("occasion", "work")
        groups[tuple(r.get(k, "") for k in fields)].append(r)
    result = []
    for key, rows in groups.items():
        dates = [r["date"] for r in rows if r.get("date")]
        chosen = {
            r["id"] for r in rows if r["signal"] in ("published", "approved", "own")
        }
        counts = Counter(r["signal"] for r in rows)
        info = dict(zip(fields, key))
        info.update(
            signals=counts,
            distinct_choices=len(chosen),
            repeated=len(chosen) >= REPEAT,
            years=Counter(d[:4] for d in dates),
            latest=max(dates, default=None),
        )
        if evidence:
            info["evidence"] = rows
        result.append(info)
    return sorted(result, key=lambda r: r["latest"] or "", reverse=True)


def signature(db, brand, args):
    # Only compare brands explicitly named for this private learning session.
    brands = {brand} | {text(data(p / "brief.json")["brand"]) for p in args.compare}
    check(len(brands) > 1, "Select projects from different brands")
    totals = defaultdict(Counter)
    fields = ("channel", "placement", "feature", "value", "language")
    for account in brands:
        for pattern in patterns(db, account, False):
            if pattern["occasion"] != "work" or pattern["collection"]:
                continue
            key = tuple(pattern[field] for field in fields)
            count = totals[key]
            count["brands_choosing"] += bool(pattern["distinct_choices"])
            count["brands_rejecting"] += bool(pattern["signals"].get("rejected"))
            count["choices"] += pattern["distinct_choices"]
    shared = [
        dict(zip(fields, key), **counts)
        for key, counts in sorted(totals.items())
        if counts["brands_choosing"] > 1 or counts["brands_rejecting"] > 1
    ]
    return {"brands_compared": len(brands), "candidates": shared}


def dismiss(db, namespace, channel, element, placement):
    """Keep the evidence for audit and deduplication, exclude it from future recall."""
    from comparisons import has

    if not has(db, "creative_notes"):
        return 0
    db.execute(
        "CREATE TABLE IF NOT EXISTS creative_hidden (note INTEGER, excluded TEXT, PRIMARY KEY(note,excluded))"
    )
    cur = db.execute(
        """INSERT OR IGNORE INTO creative_hidden SELECT id,CASE WHEN placement='' THEN ? ELSE '' END FROM creative_notes
        WHERE ((?='' AND namespace LIKE 'folder:%') OR namespace=?) AND channel=? AND element=?
        AND (?='' OR placement=? OR placement='')""",
        (placement, namespace, namespace, channel, element, placement, placement),
    )
    return cur.rowcount


def preference(db, brand, args):
    values = (
        "" if args.across else brand,
        args.scope,
        text(args.element),
        args.placement.strip(),
        text(args.observation),
        text(args.reason),
        int(args.retire),
    )
    cur = db.execute(
        "INSERT INTO revisions(brand,scope,element,placement,observation,reason,retired) VALUES(?,?,?,?,?,?,?)",
        values,
    )
    if args.retire:
        dismiss(
            db,
            "brand:" + brand if not args.across else "",
            values[1],
            values[2],
            values[3],
        )
    return {"revision": cur.lastrowid, "origin": "manager" if args.across else "brand"}


def history(db, brand):
    return [
        dict(
            row,
            status="retired" if row["retired"] else "confirmed",
            origin="brand" if row["brand"] else "manager",
        )
        for row in db.execute(
            "SELECT * FROM revisions WHERE brand IN ('',?) ORDER BY id", (brand,)
        )
    ]


def current(rows):
    latest = {(r["brand"], r["scope"], r["element"], r["placement"]): r for r in rows}
    return [r for r in latest.values() if not r["retired"]]


def profile(db, brand, args):
    from creative import feedback

    rows = history(db, brand)
    out = {
        "creative_hints": feedback(db, "brand:" + brand, ""),
        "manager": args.manager,
        "brand": brand,
        "rules": current(rows),
        "patterns": patterns(db, brand, args.evidence),
        "checks": [],
    }
    if args.history:
        out["history"] = rows
    for r in db.execute(
        "SELECT id, version, result, recorded, predictions FROM checks WHERE brand=? ORDER BY id DESC",
        (brand,),
    ):
        result = json.loads(r["result"] or "{}")
        if not args.evidence:
            result.pop("misses", None)
        if r["result"] is None:
            result["waiting_for"] = {
                key: list(answers)
                for key, answers in json.loads(r["predictions"]).items()
            }
        out["checks"].append(
            dict(
                batch=r["id"],
                recorded=r["recorded"],
                pending=r["result"] is None,
                version=json.loads(r["version"]),
                **result,
            )
        )
    return out


def defaults(db, brand, args):
    chosen = {}
    for r in current(history(db, brand)):
        if r["scope"] != args.scope or args.element and r["element"] != args.element:
            continue
        if r["placement"] and r["placement"] != args.placement:
            continue
        key = (bool(r["brand"]), bool(r["placement"]))
        if r["element"] not in chosen or key > chosen[r["element"]][0]:
            chosen[r["element"]] = (key, r)
    return [r for _, r in chosen.values()]


def choices(file):
    votes = {}
    for r in load(file):
        source, channel, choice = (text(r[k]) for k in ("id", "channel", "choice"))
        check(
            channel in CHANNELS and choice in ("A", "B"),
            "Use A or B and a supported channel",
        )
        bucket = votes.setdefault(source, {})
        check(channel not in bucket, "Duplicate check")
        bucket[channel] = choice
    return votes


def item_id(value):
    return hashlib.sha256(value.encode()).hexdigest()


def test(db, brand, args):
    pending = db.execute(
        "SELECT id,predictions FROM checks WHERE brand=? AND result IS NULL", (brand,)
    ).fetchone()
    votes = choices(args.file)
    if args.action == "predict":
        check(not pending, "Score the pending batch first")
        version = [r["id"] for r in current(history(db, brand))]
        cur = db.execute(
            "INSERT INTO checks(brand,version,predictions) VALUES(?,?,?)",
            (brand, json.dumps(version), json.dumps(votes)),
        )
        have_notes = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='creative_notes'"
        ).fetchone()
        from comparisons import reserved

        for source in votes:
            check(not reserved(db, source), "Already reserved for comparison")
            if have_notes:
                check(
                    not db.execute(
                        "SELECT 1 FROM creative_notes WHERE item=?", (item_id(source),)
                    ).fetchone(),
                    "Use unseen examples with new IDs",
                )
            for table in ("samples", "trials"):
                check(
                    not db.execute(
                        f"SELECT 1 FROM {table} WHERE source=?",
                        (source,),
                    ).fetchone(),
                    "Use unseen examples with new IDs",
                )
            db.execute(
                "INSERT INTO trials VALUES(?,?,?)", (brand, source, cur.lastrowid)
            )
        return {"batch": cur.lastrowid, "version": version, "pairs": len(votes)}
    check(pending, "No pending predictions")
    expected = json.loads(pending["predictions"])
    check(
        votes.keys() == expected.keys()
        and all(votes[k].keys() == expected[k].keys() for k in votes),
        "Supply exactly the held-out pairs and channels",
    )
    result = {"misses": []}
    for source, answers in votes.items():
        for channel, choice in answers.items():
            counts = result.setdefault(channel, {"right": 0, "total": 0})
            counts["total"] += 1
            if expected[source][channel] == choice:
                counts["right"] += 1
            else:
                result["misses"].append(
                    {
                        "id": source,
                        "channel": channel,
                        "predicted": expected[source][channel],
                        "chosen": choice,
                    }
                )
    db.execute(
        "UPDATE checks SET result=? WHERE id=?", (json.dumps(result), pending["id"])
    )
    return result


def run(root, args, fn):
    brand = text(data(root / "brief.json")["brand"])
    try:
        readonly = fn in (profile, signature, defaults)
        with closing(database(args.manager, readonly=readonly)) as db, db:
            return fn(db, brand, args)
    except sqlite3.Error as exc:
        raise ValueError(f"Cannot access personal profile: {exc}") from exc


def handle(root, args):
    emit(run(root, args, args.operation))


def commands(cmd):
    for name, fn, detail in (
        ("study", study, "Import inspected evidence from JSON or CSV"),
        (
            "signature",
            signature,
            "Compare patterns across explicitly selected projects",
        ),
        (
            "profile",
            profile,
            "Read one manager's preferences and current brand evidence",
        ),
        ("preference", preference, "Record or retire a confirmed decision"),
        ("predict", test, "Lock a blind A/B batch before the manager answers"),
        ("score", test, "Compare a locked batch with actual choices"),
    ):
        q = cmd(name, handle, detail)
        q.set_defaults(operation=fn)
        q.add_argument("--manager", required=True)
        if fn == profile:
            q.add_argument("--evidence", action="store_true")
            q.add_argument("--history", action="store_true")
        elif fn == signature:
            q.add_argument("compare", type=Path, nargs="+")
        elif fn == preference:
            q.add_argument("scope", choices=CHANNELS)
            q.add_argument("element")
            q.add_argument("observation")
            q.add_argument("--reason", required=True)
            q.add_argument("--placement", default="")
            q.add_argument(
                "--across",
                action="store_true",
                help="Explicitly share a generic rule across this manager's brands",
            )
            q.add_argument("--retire", action="store_true")
        else:
            q.add_argument("file", type=Path)
