#!/usr/bin/env python3
"""Build flat, analysis-ready tables from a snapshot's raw JSONL.

Writes into the snapshot dir:
  papers_full.csv   one row per paper: metadata + abstract + decision + meta-review + score stats
  meta_reviews.csv  one row per meta-review (all content fields)
  decisions.csv     one row per decision note

Usage: python export_full.py SNAPSHOT_DIR [SNAPSHOT_DIR ...]
"""
from __future__ import annotations

import csv
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import orcommon as oc

csv.field_size_limit(sys.maxsize)


def _raw(snap: Path, name: str) -> Path | None:
    for ext in (".jsonl.gz", ".jsonl"):
        p = snap / "raw" / f"{name}{ext}"
        if p.exists():
            return p
    return None


def _rows(snap: Path, name: str):
    p = _raw(snap, name)
    return list(oc.read_jsonl(p)) if p else []


def _join(v) -> str:
    return "; ".join(map(str, v)) if isinstance(v, list) else ("" if v is None else str(v))


def _status(venueid: str) -> str:
    for key, label in (("Withdrawn", "withdrawn"), ("Desk_Rejected", "desk_rejected"),
                       ("Rejected", "rejected"), ("/Submission", "under_review")):
        if key in venueid:
            return label
    return "accepted"


def _write(path: Path, rows: list[dict]) -> None:
    cols: list[str] = []
    for r in rows:
        cols.extend(k for k in r if k not in cols)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {path} ({len(rows)} rows)")


def _reply_rows(notes: list[dict]) -> list[dict]:
    out = []
    for n in notes:
        flat = oc.flatten_content(n.get("content"))
        out.append({
            "paper_number": oc.paper_number_from_invitations(n.get("invitations")),
            "forum": n.get("forum"), "note_id": n.get("id"),
            "signatures": _join(n.get("signatures")), "cdate": n.get("cdate"), "mdate": n.get("mdate"),
            **{k: _join(v) for k, v in flat.items()},
        })
    return out


def export(snap: Path) -> None:
    subs = _rows(snap, "submissions")
    decisions = _reply_rows(_rows(snap, "decisions"))
    metas = _reply_rows(_rows(snap, "meta_reviews"))
    _write(snap / "decisions.csv", decisions)
    _write(snap / "meta_reviews.csv", metas)

    dec_by = {d["forum"]: d for d in decisions}
    meta_by = {m["forum"]: m for m in metas}
    num_by = {r["forum"]: r["paper_number"] for r in decisions + metas if r["paper_number"]}

    ratings, confs = defaultdict(list), defaultdict(list)
    rev_csv = snap / "reviews.csv"
    if rev_csv.exists():
        with rev_csv.open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("rating_num"):
                    ratings[r["forum"]].append(float(r["rating_num"]))
                if r.get("confidence_num"):
                    confs[r["forum"]].append(float(r["confidence_num"]))
                if r.get("paper_number"):
                    num_by.setdefault(r["forum"], r["paper_number"])

    papers = []
    for s in subs:
        c = oc.flatten_content(s.get("content"))
        fid = s.get("forum") or s.get("id")
        vid = str(c.get("venueid") or "")
        d, m = dec_by.get(fid, {}), meta_by.get(fid, {})
        rs, cs = ratings.get(fid, []), confs.get(fid, [])
        papers.append({
            "forum": fid,
            "paper_number": s.get("number") or num_by.get(fid),
            "title": c.get("title"),
            "authors": _join(c.get("authors")),
            "authorids": _join(c.get("authorids")),
            "keywords": _join(c.get("keywords")),
            "primary_area": c.get("primary_area"),
            "tldr": c.get("TLDR") or c.get("tldr"),
            "abstract": c.get("abstract"),
            "venue": c.get("venue"),
            "venueid": vid,
            "status": _status(vid),
            "decision": d.get("decision"),
            "decision_comment": d.get("comment"),
            "metareview": m.get("metareview"),
            "n_reviews": len(rs),
            "ratings": ";".join(f"{x:g}" for x in rs),
            "rating_mean": round(statistics.mean(rs), 3) if rs else None,
            "rating_std": round(statistics.pstdev(rs), 3) if rs else None,
            "confidence_mean": round(statistics.mean(cs), 3) if cs else None,
            "pdf": f"https://openreview.net{c['pdf']}" if str(c.get("pdf", "")).startswith("/") else c.get("pdf"),
            "url": f"https://openreview.net/forum?id={fid}",
            "cdate": s.get("cdate"), "odate": s.get("odate"), "mdate": s.get("mdate"),
        })
    _write(snap / "papers_full.csv", papers)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for a in sys.argv[1:]:
        export(Path(a))
