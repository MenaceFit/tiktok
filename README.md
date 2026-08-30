# Viral Niches Intelligence

A TikTok viral-niche discovery and monetization intelligence engine — a real quantitative
market-intelligence tool, not a "videos with lots of views" search box.

It answers one question with actual statistics, never a guess: **which TikTok niches
currently show the best combination of viral potential, low competition, small-creator
growth, and monetization potential?**

Every number in a report is either directly observed in collected data or a reproducible
calculation over it. When the data isn't there yet, the product says "insufficient data" —
it never fabricates a conclusion.

---

## Architecture

```
TikTok / public sources
        │
        ▼
 TikTokDataProvider            (app/providers — interface + Mock + Apify implementations)
        │  normalized CreatorRecord / VideoRecord / HashtagRecord
        ▼
   Ingestion service           (app/services/ingestion.py — upsert, dedup, classify)
        │
        ▼
    PostgreSQL / SQLite        (app/database/models.py — 13 tables, see below)
        │
        ▼
   Analytics Engine            (app/analytics/* — pure, unit-tested statistics)
        │  distribution, outliers, viral multiple, competition, growth, monetization…
        ▼
 Niche Detection Engine        (app/services/niche_service.py — scoring, sub-niche clustering)
        │
        ▼
  Monetization Engine          (app/analytics/monetization.py — per-model fit + certainty)
        │
        ▼
   FastAPI REST API            (app/api/routers/*)
        │
        ▼
  Next.js Dashboard             (frontend/)
```

The **core product is the analytics layer**, not the scraper (see spec priority #60): the
provider is a thin, swappable interface so a fragile scraper never becomes the thing the
rest of the system depends on.

## Repository layout

```
backend/
  app/
    providers/      TikTokDataProvider interface, MockTikTokProvider, ApifyTikTokProvider
    analytics/       pure statistics: metrics, distribution, outliers, scoring, bias detection
    services/        ingestion, niche/creator/case-study/discovery/alert/export/AI services
    database/        SQLAlchemy models, session, init
    api/routers/      FastAPI endpoints
    taxonomy.py       niche/sub-niche taxonomy resolution (config.yaml-backed)
    config.py         Settings (env) + config.yaml loader
  worker/            Celery app + tasks (wraps the same service functions the API calls)
  tests/             pytest suite (analytics, providers, database, API)
  cli.py             local no-Redis CLI: `python cli.py scan looksmaxing`
frontend/
  app/               Next.js App Router pages (dashboard, niches, explore, creators, …)
  components/        design system (cards, badges, tables, charts) + page sections
  lib/                typed API client, shared types, hooks
config.yaml          follower buckets, view thresholds, niche taxonomy, scoring weights,
                     monetization priors — edit this, not the code, to retune the system
docker-compose.yml   postgres + redis + backend + worker + frontend
```

## Quick start (local, no Docker)

Requires Python 3.11+ and Node 20+.

```bash
# Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env        # defaults already work: TIKTOK_PROVIDER=mock, SQLite
python cli.py init-db

# Run your first scan straight from the CLI — no server needed
python cli.py scan looksmaxing

# Or start the API
uvicorn app.main:app --reload
```

```bash
# Frontend (separate terminal)
cd frontend
npm install
npm run dev
# open http://localhost:3000 — set NEXT_PUBLIC_API_BASE_URL if the API isn't on :8000
```

The bundled **mock provider** generates a statistically-plausible synthetic dataset
(seeded/deterministic, `source="mock"` on every record) so the entire pipeline — ingestion,
every statistic, every score, the whole dashboard — works with zero external credentials.
It deliberately encodes the phenomena the product exists to find: a long tail of small
accounts, a minority of "hidden winner" creators whose views far outstrip their followers,
occasional single-video outliers, and real format/hook patterns. See
`app/providers/mock_provider.py`.

## Quick start (Docker Compose)

```bash
cp .env.example .env
docker compose up --build
```

This runs Postgres, Redis, the API (`:8000`, auto-reload), a Celery worker, and the
frontend dev server (`:3000`). The compose file is a **development** stack (hot-reload,
`npm run dev`); see the Dockerfiles for the standalone production build path
(`docker build --build-arg NEXT_PUBLIC_API_BASE_URL=... frontend/`).

## Switching data providers

TikTok scraping must stay ToS-compliant and rate-limited — the architecture makes the
provider a pure implementation detail behind `TikTokDataProvider` (`search_videos`,
`search_hashtags`, `search_creators`, `get_creator`, `get_creator_videos`, `get_video`,
`get_trending_data`). Two implementations ship:

- **`mock`** (default) — the synthetic generator above. Zero setup, deterministic, used by
  the test suite.
- **`apify`** — calls Apify's REST API (`docs.apify.com/api/v2`) to run a TikTok scraper
  Actor and read its dataset, rather than embedding a scraper in this codebase. Set
  `TIKTOK_PROVIDER=apify`, `APIFY_API_TOKEN`, and optionally
  `APIFY_TIKTOK_SCRAPER_ACTOR_ID` (default `clockworks/tiktok-scraper`) in `.env`. Field
  mapping is defensive (it tries several likely key names per field and skips, with a
  logged warning, anything it can't confidently normalize) since different actors/versions
  name fields differently — verify against your chosen actor's current input/output schema
  before relying on it, and respect that actor's own rate limits and terms.

Adding a real official-API provider later means implementing the same 7 methods — nothing
else in the app changes.

## Configuration

`.env` (see `.env.example`) controls secrets, provider selection, sampling limits
(`MIN_FOLLOWERS`/`MAX_FOLLOWERS`/`MAX_CREATORS_PER_NICHE`/`MAX_VIDEOS_PER_CREATOR`/
`DATA_LOOKBACK_DAYS`), rate limiting, and the optional `ANTHROPIC_API_KEY` for AI narrative
analysis. `config.yaml` controls everything data-shaped: follower bucket boundaries, view
thresholds, the niche/sub-niche taxonomy (with keyword/hashtag anchors), Niche Opportunity
Score weights, and per-category monetization priors. Retune the product by editing
`config.yaml`, not code.

## What each score actually measures

- **`viral_multiple`** = views / followers. The single formula the product is built
  around — a 20k-follower account with a 2M-view video (100×) is a stronger signal than a
  10M-follower account's 2M-view video (0.2×).
- **Outlier detection** uses the modified z-score (median/MAD-based, Iglewicz & Hoaglin) so
  the outlier a niche's own mega-viral video represents doesn't distort the statistic
  meant to detect it.
- **Small Creator Virality Score** (0–100) is a weighted blend of: follower-size fit to the
  10k–50k priority band, sample size, median/P90 views relative to the niche, weighted
  view-threshold hit rates (1M+ counts far more than 100k+), views/follower, share rate,
  and consistency (coefficient of variation) — built so an 8-video-over-500k 15k-follower
  account outranks a 5M-follower account's single 3M-view video.
- **Niche Opportunity Score** (0–100) = weighted sum of viral potential (25%), small
  creator success (20%), growth (15%), monetization potential (15%), competition advantage
  (10%), content repeatability (10%), trend stability (5%). A missing component (e.g.
  growth before 2 snapshots exist) is excluded and the remaining weights renormalize —
  never silently scored as 0.
- **Confidence** (`insufficient_data` / `preliminary` / `reliable` / `strong`) comes from
  video-count sample-size thresholds (<100 / <500 / <2000 / 2000+) combined with data
  freshness and completeness — always shown next to a score, never implied.
- **Monetization fit** per model (creator rewards, affiliate, product, sponsorship,
  digital product, service) starts from a category prior in `config.yaml` and is only
  upgraded to `certainty: observed` when the collected captions show direct evidence
  (#ad/#sponsored disclosures). Virality and monetizability are scored independently by
  design — a very viral, poorly-monetizable niche should not automatically outrank a
  moderately viral one with strong monetization fit.
- **Bias flags** (survivorship, outlier concentration, follower-size skew, recency,
  hashtag scarcity) are computed from the actual sample being analyzed, not generic
  disclaimers.

## API

REST endpoints (see `app/api/routers/`): `/api/dashboard`, `/api/niches` (list, `/compare`,
`/{id}`, `/{id}/videos`, `/{id}/creators`, `/scan`, `/discover`), `/api/creators`
(list, `/lookup`, `/{id}`), `/api/videos`, `/api/case-studies` (+ `/hidden-winners`),
`/api/alerts` (+ `/check`), `/api/watchlist`, `/api/trends/{niche_id}` (+ `/snapshot`),
`/api/reports/{niche_id}` (+ `/export?format=csv|json|excel|pdf`). Interactive docs at
`/docs` once the API is running.

`POST /api/niches/scan` and `/discover` run through Celery tasks (`worker/tasks.py`) that
wrap the same service functions the CLI calls directly. With
`CELERY_TASK_ALWAYS_EAGER=true` (the local-dev default) they execute inline and return the
full result; in docker-compose (a real worker + Redis) they run as background jobs.

## Testing

```bash
cd backend && source .venv/bin/activate
pytest                                   # 100+ tests: analytics, providers, database, API
pytest --cov=app --cov-report=term-missing
```

Analytics functions (`viral_multiple`, `engagement_rate`, outlier detection, niche/
monetization/competition/growth/confidence scoring) are unit-tested against hand-verified
expected values, including the spec's own worked examples. API tests exercise the real
FastAPI app end-to-end (scan → report → export → alerts → watchlist → trends) against a
shared temp-file SQLite database — the same database the Celery tasks use, so
scan-triggered endpoints behave exactly as they do in production.

Frontend: `cd frontend && npm run build` type-checks and compiles every page; there's no
committed E2E suite, but every page and the primary scan → report user flow were verified
against a live backend with a headless-browser smoke pass (zero console errors) during
development.

## Known limitations (stated deliberately, not hidden)

- **Hook/format classification** is regex/keyword heuristics over caption text (see
  `app/analytics/hooks_formats.py`), not video transcription or computer vision. It's
  honest about this: unmatched text returns `"uncategorized"` rather than a guess. A
  provider that supplies real transcripts would slot into the same `hook_text`/`caption`
  fields with no other code changes.
- **Sub-niche detection** uses TF-IDF + KMeans over captions/hashtags (a lexical proxy for
  semantic similarity), not embeddings — deliberately, to need no external model or network
  call. Upgrading to a real embedding model is a drop-in replacement inside
  `app/analytics/subniches.py`.
- **Growth requires history.** A niche's `growth_rate` and trend stability are only
  computed once at least 2 (for growth) or 3 (for stability) dated snapshots exist for that
  niche — before that, the report says `insufficient_data`, not a fabricated trend. Scan
  the same niche again on a later day (or use the Trend Monitor's snapshot button) to
  populate history.
- **Bulk ingestion is per-row-batched, not fully bulk-inserted.** Ingestion and metrics
  recomputation preload existing rows via batched `IN (...)` queries (not a query per row —
  the anti-pattern the spec explicitly calls out) but still use ORM object-level
  `session.add()`. At real production scale (tens of thousands of creators per niche),
  switching to `bulk_insert_mappings`/COPY-based loading would meaningfully help; the current
  code comfortably handles a demo-scale scan (hundreds of creators, tens of thousands of
  videos) in single-digit seconds.
- **No Alembic migrations yet** — `init_db()` uses `create_all`, fine for a fresh database;
  schema changes on an existing database would need a manual migration today.
- **AI qualitative analysis is optional and additive.** Without `ANTHROPIC_API_KEY` set,
  every quantitative section of a report still works; Claude only ever receives the
  already-computed structured report (see `app/services/ai_service.py`'s system prompt) and
  is instructed to never invent a metric.

## Tech stack

Backend: Python, FastAPI, SQLAlchemy 2.0, PostgreSQL/SQLite, Redis, Celery, pandas, NumPy,
scikit-learn, Anthropic SDK. Frontend: Next.js (App Router) 16, TypeScript, Tailwind CSS,
Recharts, lucide-react.
