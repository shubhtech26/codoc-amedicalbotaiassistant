## CoDoc – Commonly Confused Conditions (Prototype)

This repository contains a working backend powered by FastAPI and BioBERT-style embeddings to surface "commonly confused" conditions for a diagnosed disease. It returns:

- Probability of misdiagnosis (normalized similarity)
- Short description
- Comparison of seriousness
- Overlap of symptoms
- Curated health information resources

The repo also includes instructions and a sample Flutter UI you can generate locally.

### Quick start

1) Backend (Python 3.10+ recommended)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements-lite.txt  # smallest deps; BioBERT optional below
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

2) Test in browser

- Open `http://localhost:8000/docs` to try `POST /confusions` with `{ "disease": "Diabetes Type 2" }`.

3) Flutter client (optional)

Generate a Flutter app and replace its `lib/main.dart` with the file shown in `flutter_client_sample/main.dart`.

```bash
flutter create codoc_app
cd codoc_app
# Replace lib/main.dart with ../flutter_client_sample/main.dart content
flutter run
```

### Use BioBERT (optional)

If you want BioBERT embeddings (better quality), install heavier deps and set env:

```bash
pip install -r backend/requirements.txt
export EMBEDDING_BACKEND=biobert
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

### Notes

- The model uses mean-pooled embeddings from `dmis-lab/biobert-v1.1` (free on Hugging Face). If model download fails, set `EMBEDDING_BACKEND=tfidf` to use a light TF‑IDF fallback.
- This is a clinical education prototype. It is not medical advice.


