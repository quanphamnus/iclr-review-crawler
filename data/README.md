# ICLR 2024–2027 reviews, meta-reviews and decisions

Ready-to-use CSV exports of every public review, meta-review and decision of
ICLR 2024, 2025, 2026 and 2027, plus paper metadata. 2024–2026 were crawled from OpenReview
on **2026-11-26** with `crawl_reviews.py` + `export_full.py` from this repository; for
2027 see [ICLR 2027](#iclr-2027-initial-and-final-reviews) below.

| Year | Papers | Reviews | Meta-reviews | Decisions |
|---|---|---|---|---|
| 2024 | 7,404 | 28,028 | 5,781 | 5,780 |
| 2025 | 11,672 | 46,748 | 8,727 | 8,727 |
| 2026 | 19,814 | 75,859 | 14,175 | 14,175 |
| 2027 | 42,762 | 125,613 initial / 126,483 final | 32,950 | 32,951 |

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

## ICLR 2027: initial and final reviews

`data/iclr2027/` has two versions of every review, written by `package_year.py`:

```
data/iclr2027/
├── papers_full.csv.gz               one row per paper (final snapshot), plus ratings_initial,
│                                    rating_mean_initial, has_pdf, pdf_path
├── reviews_initial_part<N>.csv.gz   reviews as first released (snapshot 2026-11-06, before the rebuttal)
├── reviews_final_part<N>.csv.gz     reviews after the decisions (snapshot 2026-12-21)
├── meta_reviews.csv.gz
└── decisions.csv.gz
```

- The two review sets have the same columns; join them on `review_id`. 125,608 reviews are
  in both, 875 were posted after 2026-11-06 (final only), 5 were deleted (initial only).
  21,253 reviews changed their rating between the two.
- 2027 review fields: `paper_summary`, `critical_strengths`, `critical_weaknesses`,
  `questions_for_authors`, `soundness`, `presentation`, `informativeness`, `rating`,
  `confidence`, … Ratings are integers **1–4**.
- Use `decision` for the result (`Accept` 10,876, `Conditional Accept` 19, `Reject` 22,056).
  On 2026-12-21 the venue had not yet moved papers to their final venue, so `status` is
  still `under_review` for every non-withdrawn, non-desk-rejected paper, and `venue` does not
  say Oral/Poster.
- 76 reviews belong to papers no longer in the venue's paper list.
- PDFs (238 GB) are not in git. They are in a private Hugging Face dataset,
  `ngocquanofficial/iclr2027-submissions`, at `pdf_path` (`pdfs/<first character of the id,
  lowercased>/<forum>.pdf`); 42,695 papers have one (`has_pdf`). A PDF is the version on
  OpenReview when it was downloaded (2026-11-17 to 2026-11-20), often a revision made during the
  rebuttal, not necessarily the version the reviewers read. PDFs of 50 MB or more were not
  downloaded. The ICLR reviewer banner is still in them.

Load:

```python
import glob
import pandas as pd

d = "data/iclr2027"
papers  = pd.read_csv(f"{d}/papers_full.csv.gz")
initial = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(f"{d}/reviews_initial_part*.csv.gz")))
final   = pd.concat(pd.read_csv(f) for f in sorted(glob.glob(f"{d}/reviews_final_part*.csv.gz")))
both = initial.merge(final, on="review_id", suffixes=("_initial", "_final"))
```

To rebuild it:

```bash
S=snapshots/ICLR_cc_2027_Conference
uv run python crawl_reviews.py --venue ICLR.cc/2027/Conference --label final-2026-12-21
uv run python export_full.py $S/20261106T141548Z_first-release $S/<final snapshot dir>
uv run python package_year.py --initial $S/20261106T141548Z_first-release \
    --final $S/<final snapshot dir> --pdfs <folder of forum.pdf> --out data/iclr2027
```

To refresh or extend the data, see the main [README](../README.md).
