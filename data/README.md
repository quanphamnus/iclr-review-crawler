# ICLR 2024–2026 reviews, meta-reviews and decisions

Ready-to-use CSV exports of every public review, meta-review and decision of
ICLR 2024, 2025 and 2026, plus paper metadata. Crawled from OpenReview on
**2026-11-26** with `crawl_reviews.py` + `export_full.py` from this repository.

| Year | Papers | Reviews | Meta-reviews | Decisions |
|---|---|---|---|---|
| 2024 | 7,404 | 28,028 | 5,781 | 5,780 |
| 2025 | 11,672 | 46,748 | 8,727 | 8,727 |
| 2026 | 19,814 | 75,859 | 14,175 | 14,175 |

Papers include accepted, rejected, withdrawn and desk-rejected submissions.

## Files

```
data/iclr<year>/
├── papers_full.csv.gz        one row per paper
├── reviews_part<N>.csv.gz    one row per review (split to stay under GitHub's file-size limit)
├── meta_reviews.csv.gz       one row per meta-review
└── decisions.csv.gz          one row per decision
```

All files are gzip-compressed UTF-8 CSV with a header row; every `reviews_part*`
file has the same header. Join on `forum` (the OpenReview paper id).

**`papers_full`**: `forum`, `paper_number`, `title`, `authors`, `authorids`,
`keywords`, `primary_area`, `tldr`, `abstract`, `venue` (e.g. `ICLR 2025 Oral`),
`venueid`, `status`, `decision`, `decision_comment`, `metareview`, `n_reviews`,
`ratings`, `rating_mean`, `rating_std`, `confidence_mean`, `pdf`, `url`, timestamps.

- `status` is where the paper ended up: `accepted` / `rejected` / `withdrawn` / `desk_rejected`.
- `decision` is the decision note (`Accept (Oral)`, `Accept (Poster)`, `Reject`, …).
  Withdrawn and desk-rejected papers usually have none. A paper accepted and later
  withdrawn has `decision=Accept…` and `status=withdrawn`.
- ICLR 2026 has no Spotlight track; only Oral and Poster.
- List fields (`authors`, `keywords`, `ratings`) are separated by `; ` or `;`.

**`reviews`**: `forum`, `paper_number`, `paper_title`, `paper_venueid`, `review_id`,
`reviewer` (anonymous id), `rating_num`, `confidence_num` (numeric parts of the scores),
timestamps, and every review field as written: `summary`, `strengths`, `weaknesses`,
`questions`, `rating`, `confidence`, `soundness`, `presentation`, `contribution`, …

Timestamps (`cdate`, `mdate`, …) are Unix epoch **milliseconds**.
Rating scales differ by year, so compare scores within a year.

## Load

```python
import glob
import pandas as pd

year = 2025
papers  = pd.read_csv(f"data/iclr{year}/papers_full.csv.gz")
reviews = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(f"data/iclr{year}/reviews_part*.csv.gz")))
metas   = pd.read_csv(f"data/iclr{year}/meta_reviews.csv.gz")

# e.g. average rating by decision
print(papers.groupby("decision")["rating_mean"].describe())
```

Shell: `zcat data/iclr2025/papers_full.csv.gz | head`.

## License and use

Reviews, meta-reviews and decisions are published on OpenReview under
**CC BY 4.0**; credit OpenReview and ICLR, and link the paper
(`url` column) when you reuse them. Paper titles and abstracts belong to their
authors. Reviewers are anonymous: do not try to deanonymize them.

To refresh or extend the data, see the main [README](../README.md).
