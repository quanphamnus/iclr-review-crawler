#!/usr/bin/env python3
"""Package one venue year for sharing: gzip CSVs in data/<year>/ and an index of the PDFs.

Inputs: the snapshot taken when reviews went public (initial reviews), a snapshot taken
after the decisions (final reviews, meta-reviews, decisions; run export_full.py on it
first), and optionally a folder of <forum>.pdf files.

Writes to OUT:
  papers_full.csv.gz           export_full.py's table of the final snapshot, plus
                               ratings_initial / rating_mean_initial (initial snapshot),
                               has_pdf, pdf_path (path in the Hugging Face repo, pdfs/<c>/<forum>.pdf)
  reviews_initial_part<N>.csv.gz  reviews of the initial snapshot
  reviews_final_part<N>.csv.gz    reviews of the final snapshot (same columns; join on review_id)
  meta_reviews.csv.gz, decisions.csv.gz
With --link-pdfs DIR, also hard-links every PDF of a paper in the table to
DIR/pdfs/<c>/<forum>.pdf, where <c> is the lowercased first character of the id
(36 folders, case-insensitive file systems safe). PDFs of ids not in the table are skipped.

Usage:
  python package_year.py --initial SNAP --final SNAP --pdfs /data1/.../pdfs \
      --out data/iclr2027 [--link-pdfs /data1/.../hf_staging]
"""
from __future__ import annotations

import argparse
import csv
import gzip
import os
import sys
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROWS_PER_PART = 15000  # keeps each part around 30-40 MB gzipped, under GitHub's 50 MB warning


def read(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(path: Path, rows: list[dict], fields: list[str]) -> None:
    with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {path} ({len(rows)} rows)")


def write_parts(out: Path, name: str, rows: list[dict]) -> None:
    fields = list(rows[0])
    for i in range(0, len(rows), ROWS_PER_PART):
        write(out / f"{name}_part{i // ROWS_PER_PART + 1}.csv.gz", rows[i:i + ROWS_PER_PART], fields)


def pdf_path(forum: str) -> str:
    return f"pdfs/{forum[0].lower()}/{forum}.pdf"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--initial", type=Path, required=True)
    ap.add_argument("--final", type=Path, required=True)
    ap.add_argument("--pdfs", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--link-pdfs", type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    have = {p.stem for p in a.pdfs.glob("*.pdf")} if a.pdfs else set()
    initial = {r["forum"]: r for r in read(a.initial / "papers_full.csv")}
    papers = read(a.final / "papers_full.csv")
    for p in papers:
        i = initial.get(p["forum"], {})
        p["ratings_initial"] = i.get("ratings", "")
        p["rating_mean_initial"] = i.get("rating_mean", "")
        p["has_pdf"] = int(p["forum"] in have)
        p["pdf_path"] = pdf_path(p["forum"]) if p["forum"] in have else ""
    write(a.out / "papers_full.csv.gz", papers, list(papers[0]))

    write_parts(a.out, "reviews_initial", read(a.initial / "reviews.csv"))
    write_parts(a.out, "reviews_final", read(a.final / "reviews.csv"))
    for name in ("meta_reviews", "decisions"):
        rows = read(a.final / f"{name}.csv")
        write(a.out / f"{name}.csv.gz", rows, list(rows[0]))

    if a.link_pdfs:
        n = 0
        for p in papers:
            if p["has_pdf"]:
                dst = a.link_pdfs / p["pdf_path"]
                dst.parent.mkdir(parents=True, exist_ok=True)
                if not dst.exists():
                    os.link(a.pdfs / f"{p['forum']}.pdf", dst)
                n += 1
        print(f"linked {n} PDFs under {a.link_pdfs / 'pdfs'}")


if __name__ == "__main__":
    main()
