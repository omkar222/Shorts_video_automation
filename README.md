# GOLD2LOLO — Gold and Silver Shorts

Silent 15-second vertical videos, based on the supplied reference style. No AI, voice or paid API is needed for rendering. GitHub Actions runs on changes to `rates.json` pushed to `main` or manually. Local mode produces downloadable artifacts; private mode additionally uploads to YouTube. A private upload is not a native mobile Shorts draft and may not support adding trending music afterward.

## Start

Create a private GitHub repository, extract this ZIP, and run from the extracted directory:

```bash
git init -b main
git add .
git commit -m "Initial Shorts automation"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

Enable Actions. The included rates are examples marked unverified; the first push may fail validation intentionally. In Actions > Gold and Silver Shorts > Run workflow choose `demo` to test without uploading. Download the `gold-silver-short` artifact from the run summary. For local testing install Python 3.10+, FFmpeg and ffprobe on PATH, then `pip install -r requirements.txt` and `python main.py --demo`.

## Daily input

Edit `rates.json` on GitHub, replacing the example records with verified yesterday and today entries (IST). Both gold (24K) and silver inputs are INR per gram. Silver is multiplied by 1000 for display. Append a new record each day; latest two must be consecutive and verified. Do not mark sample values verified. Commit to main. No Paytm API or scraping is implemented. Workflow generates MP4 and metadata JSON; download and import into the YouTube mobile editor to add music and save a native draft. Artifacts expire after 14 days.

## Private mode (optional)

1. In Google Cloud enable YouTube Data API v3, configure OAuth consent and create a Desktop OAuth client. Add your account as test user if required.
2. Locally save client JSON as `credentials/client_secret.json`, install requirements and run `python authorize.py`. Select the intended YouTube channel. Never commit credentials.
3. Copy the entire contents of `credentials/token.json` to repository Settings > Secrets and variables > Actions > New repository secret named `YOUTUBE_TOKEN_JSON`.
4. Under Variables create `SHORTS_MODE` = `private` for automatic private upload on rate commits, or leave it unset/`local` for artifact-only mode. Manual workflow dispatch can override with `private`, `local` or `demo`.
5. Ensure the repository permits the workflow token to write contents and create tags. Private mode reserves `youtube-attempt-YYYY-MM-DD` remotely before upload, preventing repeat attempts in this repository. Do not delete a marker unless you have confirmed no video was uploaded and deliberately want a retry. Failed or uncertain attempts require checking YouTube Studio. Do not run competing upload tools. OAuth testing refresh tokens may expire after seven days; reauthorize if necessary. API quota and account restrictions apply.

Private mode never sets public or unlisted visibility. There is no official API to create a native Shorts editor draft or choose trending library music. For music use local mode. Google OAuth and live uploads have not been tested with your account.

## Files

`main.py`: validation, calculations, metadata and orchestration. `animation.py`: drawing and FFmpeg. `youtube_upload.py`: OAuth refresh and private upload. `authorize.py`: one-time local setup. `.github/workflows/generate.yml`: CI trigger and artifact publishing. No background polling is necessary. GitHub Actions runs on commits, not unsaved local edits. Reference layout is recreated programmatically, not pixel-identical; output is silent 1080x1920 at 30 fps. Keep credentials private and review generated content before publishing.
