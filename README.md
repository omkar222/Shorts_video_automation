# GOLD2LOLO — Gold & Silver Shorts Automation

## Overview
Python automation for daily 15-second silent Shorts comparing yesterday and today’s Paytm prices. Generates animated MP4, percentage changes and SEO metadata; optionally uploads privately to YouTube via GitHub Actions.

**Stack:** Python, Pillow, FFmpeg/ffprobe, GitHub Actions, YouTube Data API v3, OAuth 2.0. Output: 1080×1920, 30 FPS, 9:16, no audio. Functional design with separate animation and upload modules.

## File summary

| File | Purpose |
|---|---|
| `main.py` | Input validation, price calculations, metadata and orchestration |
| `animation.py` | Frame drawing, FFmpeg encoding and video validation |
| `youtube_upload.py` | OAuth refresh, duplicate guard, private upload and receipt |
| `authorize.py` | One-time local browser authorization |
| `rates.json` | Daily manually verified Paytm input |
| `demo.json` | Sample test input |
| `.github/workflows/generate.yml` | CI trigger, dependencies, execution modes and artifacts |
| `requirements.txt` | Python dependencies |
| `.gitignore` | Excludes credentials, output, cache and virtual environment |
| `README.md` | Project documentation |
| `credentials/` | Local-only OAuth files; never commit |
| `output/` | Generated files; ignored by Git |

## Daily input
Update `rates.json` with actual Paytm prices. Example values below are illustrative and intentionally unverified.

```json
{
  "source": "Paytm",
  "gold_unit": "INR/g",
  "silver_unit": "INR/g",
  "rates": [
    {"date": "2026-12-27", "gold": 13013.52, "silver": 158.41, "verified": false},
    {"date": "2026-12-28", "gold": 12878.39, "silver": 156.06, "verified": false}
  ]
}
```

- Use YYYY-MM-DD dates, at least two records, no duplicate dates.
- Latest two dates must be consecutive; latest must be today IST for real runs.
- Set both latest records to `verified: true` only after checking actual prices.
- Both prices are INR/gram, finite, positive and at most 1,000,000. Silver is converted to INR/kg (×1000).
- Percentage change = `(current - previous) / previous * 100`.
- No automatic Paytm API or scraping is implemented.

## Local execution (Windows PowerShell)
Install Python 3.10+ and FFmpeg/ffprobe on PATH. Run from the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py --demo
python main.py
```

## GitHub Actions
Push project files to `main` and enable Actions. A commit changing `rates.json` triggers the workflow automatically. Alternatively use **Actions → Gold and Silver Shorts → Run workflow**.

| Mode | Command | Result |
|---|---|---|
| local | `python main.py` | Daily video and metadata |
| demo | `python main.py --demo` | Sample video and metadata, no upload |
| private | `python main.py --upload` | Daily video and private upload |

Mode priority: manual input → repository variable `SHORTS_MODE` → `local`. Manual dispatch defaults to local; explicitly select private for manual upload. Runner: Ubuntu, Python 3.12, 20-minute timeout.

## YouTube authentication (one-time)
1. Create Google Cloud project, enable YouTube Data API v3, configure OAuth consent and add test user if needed.
2. Create Desktop app OAuth client; save downloaded JSON locally as `credentials/client_secret.json`.
3. Run `python authorize.py`, select intended channel and grant consent. This creates `credentials/token.json` using the `youtube.upload` scope.
4. GitHub → Settings → Secrets and variables → Actions: add repository secret `YOUTUBE_TOKEN_JSON` containing the entire token JSON.
5. Run workflow manually in private mode and verify in YouTube Studio.
6. Set repository variable `SHORTS_MODE=private` to enable automatic private uploads; leave unset or local for artifact-only generation. Workflow needs contents write permission for tags.

Never commit credentials. GitHub uses the secret directly. External OAuth Testing refresh tokens generally expire after seven days; reauthorize and replace the secret if needed.

## Execution flow
```mermaid
flowchart TD
    A[Verify Paytm prices] --> B[Commit rates.json]
    B --> C[GitHub Actions]
    C --> D[Validate input and calculate changes]
    D --> E[Generate video and metadata]
    E --> F{Private mode?}
    F -->|No| I[Save artifacts]
    F -->|Yes| G[Authenticate and reserve date tag]
    G --> H[Private upload and receipt]
    H --> I
```

## Duplicate validation
Private mode checks and creates remote tag `youtube-attempt-YYYY-MM-DD` before uploading. Existing tags block repeat attempts. Workflow concurrency also serializes runs. Local and demo modes do not create tags. A tag marks an attempt, not confirmed success. If upload fails, check YouTube Studio and ensure no upload is in progress before deliberately removing the tag and retrying. Manual uploads are not detected.

## Outputs
| File | Content |
|---|---|
| `output/YYYY-MM-DD.mp4` | Daily animation |
| `output/YYYY-MM-DD.json` | Title, description and tags |
| `output/YYYY-MM-DD.upload.json` | Successful private upload receipt |
| `output/demo.mp4`, `output/demo.json` | Demo outputs |

GitHub → Actions → workflow run → Summary → Artifacts → `gold-silver-short` (14-day retention).

## Daily checklist
- [ ] Verify Paytm prices and update rates.json.
- [ ] Commit to main and check workflow result.
- [ ] Review video artifact or private upload in YouTube Studio.
- [ ] Add music where supported and publish manually.

## Limitations and status
Private upload is not a native Shorts editor draft. Use local mode and import the MP4 into the mobile Shorts editor for trending music. No automatic public publishing. GitHub usage limits, API quotas and OAuth restrictions apply. Laptop need not run after setup. Successful workflow and authentication execution reported by project owner; live repository not independently inspected.
