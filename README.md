# Comic Book Scoring MVP

Minimal runnable MVP with:
- `scoring_rules.yaml`
- FastAPI `/score` endpoint
- Simple web form + report page

## 1) Create conda environment

```bash
conda create -y -n comic_score python=3.11
conda install -y -n comic_score -c conda-forge fastapi uvicorn pyyaml python-multipart
```

## 2) Run

```bash
conda activate comic_score
which python
python --version
uvicorn app.main:app --reload
```

Open: <http://127.0.0.1:8000>

If `python` points to system Python on your machine, run uvicorn by absolute path:

```bash
/Users/liuyajie/anaconda3/envs/comic_score/bin/uvicorn app.main:app --reload
```

## 3) API example

```bash
curl -X POST http://127.0.0.1:8000/score \
  -H "Content-Type: application/json" \
  -d '{
    "photo_quality": "clear_and_complete",
    "defects": {
      "crease": "moderate",
      "spine_wear": "minor",
      "corner_damage": "none",
      "tears": "none",
      "stains": "minor",
      "page_yellowing": "minor",
      "binding_damage": "none"
    },
    "missing_pages": false,
    "restored_or_repaired": false,
    "writing_or_stamp_inside": false
  }'
```

## 4) Fastest deploy path: Render (recommended)

Files already included:
- `render.yaml`
- `Procfile`

Commands to push this project to GitHub:

```bash
cd "/Users/liuyajie/Documents/LLM/Comic Book Scoring"
git init
git add .
git commit -m "comic scoring mvp + deploy config"
git branch -M main
git remote add origin <YOUR_GITHUB_REPO_URL>
git push -u origin main
```

Deploy on Render:
1. Open Render dashboard.
2. Click `New +` -> `Blueprint`.
3. Select your GitHub repo.
4. Render reads `render.yaml` and deploys automatically.
5. After deploy, open `https://<your-render-domain>/`.

Health check endpoint:
- `https://<your-render-domain>/healthz`

## 5) Railway (alternative)

Files already included:
- `railway.json`
- `Procfile`

Railway CLI commands:

```bash
cd "/Users/liuyajie/Documents/LLM/Comic Book Scoring"
railway login
railway init
railway up
```

Then open the generated public domain from Railway dashboard.
