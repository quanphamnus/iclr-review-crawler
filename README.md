# OpenReview Review Snapshotter

Take immutable, timestamped snapshots of all public reviews (and optionally
meta-reviews, decisions and comments) of an OpenReview venue, then diff two
snapshots to see which reviews were added, removed or edited and how scores moved
after the rebuttal.

- **Immutable snapshots**: raw API JSONL + flat CSVs + a manifest with per-file and per-review SHA-256 hashes, so changes are detected from content rather than `tmdate`.
- **Resumable**: an interrupted crawl continues from its saved cursor.
- **Venue-agnostic**: field names (rating, confidence, ...) are read from the venue config, so it is not tied to ICLR 2027.
- **Fast**: bulk, cursor-paginated queries (~1000 notes/request); a full ICLR crawl takes minutes.

## Install

Uses [uv](https://docs.astral.sh/uv/) (Python 3.10+):

```bash
uv sync                  # creates .venv and installs dependencies
```

Commands below use `uv run`; alternatively activate the environment
(`source .venv/bin/activate`) and call `python` directly.
Plain pip also works: `pip install -r requirements.txt`.

## Authentication

OpenReview blocks anonymous access to `/notes`, so a (free) OpenReview account is required.
Put credentials in a `.env` file (git-ignored) and load it before running:

```bash
printf 'OPENREVIEW_USERNAME=you@example.com\nOPENREVIEW_PASSWORD=your-password\n' > .env
chmod 600 .env
set -a; . ./.env; set +a
```

Never commit credentials. The scripts only read the `OPENREVIEW_*` environment variables.

## Quick start

```bash
# 1. Check login and whether reviews are public yet (downloads nothing)
uv run python check_setup.py --venue ICLR.cc/2027/Conference

# 2. Take a snapshot
uv run python crawl_reviews.py --venue ICLR.cc/2027/Conference --label first-release

# 3. Later (e.g. after the rebuttal), take another one, with comments
uv run python crawl_reviews.py --venue ICLR.cc/2027/Conference --kinds all --label second

# 4. Compare the two
uv run python diff_snapshots.py \
  snapshots/ICLR_cc_2027_Conference/<first-release-dir> \
  snapshots/ICLR_cc_2027_Conference/<second-dir> \
  --out diff_out
```

Resume an interrupted crawl:

```bash
uv run python crawl_reviews.py --resume <snapshot-dir> --venue <same venue as that snapshot>
```

> **Always pass `--venue` with `--resume`.** The venue is not read back from the
> snapshot; without it the default (`ICLR.cc/2027/Conference`) is used and a snapshot
> of another venue gets mixed data. If that happens, delete the snapshot and re-crawl.

### Past venues (e.g. ICLR 2024–2026)

The same command works for finished venues; reviews, meta-reviews and decisions are all included:

```bash
for y in 2024 2025 2026; do
  uv run python crawl_reviews.py --venue ICLR.cc/$y/Conference --label full
done
uv run python export_full.py snapshots/ICLR_cc_202[456]_Conference/*_full
```

Past venues hide the venue-level review invitation, so the bulk query returns
nothing; the crawler detects this and reads each paper's replies instead (log line
`using direct-replies fallback`). Expect a few minutes per year (ICLR 2026: ~20k
papers, ~76k reviews). Run long crawls inside `tmux`/`screen` or with `nohup`.

### Paper-level table with decisions (`export_full.py`)

`papers.csv` keeps only scores. For analysis, run `export_full.py` on one or more
snapshot dirs; it adds to each:

| File | One row per | Contents |
|---|---|---|
| `papers_full.csv` | paper | title, authors, keywords, primary area, TL;DR, abstract, `venue` (e.g. `ICLR 2025 Oral`), `status` (accepted / rejected / withdrawn / desk_rejected / under_review), `decision`, meta-review text, rating mean/std, confidence mean, PDF + forum URL |
| `meta_reviews.csv` | meta-review | all meta-review fields |
| `decisions.csv` | decision | decision + comment |

`status` comes from where the paper ended up (`venueid`), `decision` from the decision
note, so a paper accepted and later withdrawn has `decision=Accept…`, `status=withdrawn`.

### Auto-snapshot the moment reviews go public

```bash
nohup uv run python watch_and_crawl.py --venue ICLR.cc/2027/Conference \
  --interval 300 --followups 24h,7d,21d > /dev/null 2>&1 &
```

The watcher polls every 5 minutes and fires only when enough reviews are readable
(`--min-count`, default 50) and at least one is public, so reviews of your own
papers cannot trigger it early. It then takes a `first-release` snapshot plus the
follow-ups. Progress is kept in `watch_state.json`; restarts do not duplicate snapshots.
Use `--once` to run it from cron, or `--notify-cmd` to run a command when done.

## Options (`crawl_reviews.py`)

| Flag | Meaning |
|---|---|
| `--venue` | venue group id (default `ICLR.cc/2027/Conference`) |
| `--label` | suffix for the snapshot directory |
| `--kinds` | `review,meta_review,decision` (default) or `all` (adds `comment`, `rebuttal`) |
| `--resume DIR` | continue an interrupted snapshot (pass the same `--venue` too) |
| `--limit N` | smoke test: N notes per stream (manifest marked `partial`) |
| `--skip-submissions` | do not download the papers themselves |
| `--replies-mode` | `parent` (bulk), `forum` (per-paper), `auto` (default) |
| `--sleep`, `--page-size` | politeness / paging controls |
| `--no-gzip`, `--no-csv` | output format |

## Output

```
snapshots/<venue>/<UTC-timestamp>_<label>/
├── raw/*.jsonl.gz     # notes exactly as returned by the API (archival copy)
├── reviews.csv        # one row per review; all content fields, content_sha256
├── papers.csv         # one row per paper: ratings, mean/min/max, forum URL
├── papers_full.csv    # (export_full.py) metadata + abstract + decision + meta-review
├── meta_reviews.csv   # (export_full.py)
├── decisions.csv      # (export_full.py)
├── venue_config.json  # venue config at snapshot time
├── manifest.json      # counts, SHA-256 of every file, parameters, timing
└── crawl.log
```

`diff_snapshots.py` writes `diff.json` and `diff.md`: added/removed/edited reviews,
rating changes (before → after, with direction) and a unified diff of every edited text field.

## Data

**Ready-made data for ICLR 2024–2027** (papers with decisions and meta-reviews,
all reviews; for 2027 both the initial and the final reviews) is in [`data/`](data/README.md) as compressed CSVs; no account or
crawling needed.

Full snapshots (`snapshots/`, including raw API JSON) are hundreds of MB each
(`reviews.csv` alone is ~490 MB for ICLR 2027) and are git-ignored; reproduce them
by running the crawler with your own account.

Reviews are public but belong to their authors. Check OpenReview's terms and the
conference policy before redistributing them or training models on them. ICLR is
double-blind: do not attempt to deanonymize reviewers, and avoid publishing
labels about specific papers or authors based on unverified review claims.

## Tests

```bash
uv run python selftest.py     # offline: fake API with 10k reviews, covers paging, resume, diff, watcher
```

## Known limitations

- `--replies-mode forum` sees only direct replies of each paper; the default `parent` mode also gets comments nested under reviews.
- Only what your account can read is captured; before release you see just your own papers/reviews.
- A review deleted between snapshots appears in `removed_ids` of the diff.
