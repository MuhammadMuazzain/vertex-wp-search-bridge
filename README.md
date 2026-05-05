# Vertex AI Search Engine

Full-stack reference application for **semantic search on your own content** using **Google Cloud Vertex AI Search** (Discovery Engine / Agent Builder), with optional **WordPress-shaped ingestion**, **GA4-friendly analytics payloads**, and **SEO-oriented result fields**. The stack is a **FastAPI** backend, **React** demo UI, and deployable **Cloud Run** + **Cloud Build** configuration.

## Maintainer

**Muhammad Muazzain**  
Email: [muhammadmuazzain07@gmail.com](mailto:muhammadmuazzain07@gmail.com)

Repository:

```sh
git clone https://github.com/MuhammadMuazzain/vertex-wp-search-bridge.git
cd vertex-wp-search-bridge
```

## License

This project is licensed under the **Apache License 2.0** — see [`LICENSE`](LICENSE).

## What you get

- **Vertex AI Search** integration: snippets, extractive answers/segments, optional generative summary with citations, query expansion, spell correction.
- **Content pipeline**: upload PDFs to GCS, NDJSON import into a Vertex datastore, search via your app’s engine.
- **WordPress-style patterns** (no WordPress core or plugin in this repo): REST-shaped post ingest, simulated publish webhook, plain-text indexing with **canonical URL** preserved in `structData`.
- **Analytics**: each search response includes a **`ga4_event`** object shaped like a GA4 `search` event for Measurement Protocol or client forwarding.
- **Demo UI**: search bar, parameter panel, results with permalink-style links when `canonical_url` is present, expandable GA4 JSON preview.

## Architecture (high level)

1. **Cloud Storage** — Source files (PDFs, generated WordPress plain text, NDJSON sidecars).
2. **Vertex AI Search** — Datastore + Search app (engine) configured in Google Cloud Console.
3. **Backend** — FastAPI calls Discovery Engine APIs; serves API and (in production build) static React app.
4. **Frontend** — React app (Create React App) talking to the API (default `http://localhost:8000` in dev).

Optional: **Cloud Build** builds the Docker image and deploys to **Cloud Run** using [`cloudbuild.yaml`](cloudbuild.yaml). Adjust image name, service name, and region to match your project.

## Prerequisites

- Python **3.10+** (Dockerfile uses 3.12).
- Node.js **18+** (Dockerfile uses 22) for the frontend.
- A Google Cloud project with **Vertex AI Search / Discovery Engine**, **Cloud Storage**, and IAM set up for your service account.
- Environment variables in `backend/.env` (see below).

## Environment variables

Configure `backend/.env` (do not commit secrets). Typical keys include:

| Variable | Purpose |
|----------|---------|
| `PROJECT_ID` | GCP project ID |
| `LOCATION` | Discovery Engine location (e.g. `global`) |
| `AGENT_APPLICATION_ID` | Search app / engine ID |
| `DATASTORE_ID` | Target datastore ID |
| `BUCKET_NAME` | GCS bucket for uploads and NDJSON |

Use the [Vertex AI Search documentation](https://cloud.google.com/generative-ai-app-builder/docs) to create the datastore and engine and to match IDs.

## Local development

### Backend

```sh
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# Unix: source venv/bin/activate
pip install -r requirements.txt
```

Copy and edit `.env`, then run:

```sh
uvicorn main:app --reload
```

For local API-only development, **comment out** the static mount at the bottom of `backend/main.py` (the `StaticFiles` line) so the React dev server can proxy or you avoid path conflicts.

### Frontend

```sh
cd frontend
npm install
npm start
```

Point the API base URL in `frontend/src/api/backend.js` at your backend (default `http://localhost:8000`).

## HTTP API (summary)

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/ping` | Health check |
| `POST` | `/search` | Search (`QueryModel` JSON body) |
| `GET` | `/search` | Same search via query string (`q`, plus optional tuning params) |
| `POST` | `/upload` | PDF upload to GCS |
| `POST` | `/datastore/import` | NDJSON import for PDF pipeline |
| `POST` | `/ingest/wordpress` | WordPress REST-shaped JSON → strip HTML → GCS text + NDJSON import |
| `POST` | `/webhook/wordpress` | Webhook-compatible body (`post` wrapper supported) → same ingest |

Search responses add:

- **`meta`**: `{ query, result_count, search_type: "vertex_ai_semantic" }`
- **`ga4_event`**: `{ name: "search", params: { search_term, results_count, engagement_type: "ai_semantic" } }`
- Per-hit fields when present in **`structData`**: `slug`, `canonical_url`, `title`, `excerpt`, `date` (alongside native Discovery payload).

Full request/response models are defined in [`backend/main.py`](backend/main.py).

## WordPress integration (reference)

Designed so a future **WordPress plugin or theme** can call this API without reinventing payloads.

### Webhook (`POST /webhook/wordpress`)

Point a publish/update notifier to:

`https://YOUR_API_HOST/webhook/wordpress`

Body: same JSON as `/wp-json/wp/v2/posts/{id}`, or `{ "post": { ... } }`.

Required semantics: `id`, `title.rendered`, `content.rendered`, `excerpt.rendered`, `slug`, `link`, `date`, `categories`, `tags`. HTML is stripped from content and excerpt; **`link`** is stored as **`canonical_url`** for search hits.

Use **`POST /ingest/wordpress`** for scripted tests with the same JSON.

### Replacing WP native search

- **`GET /search?q=…`** or **`POST /search`** from PHP or the block editor (via REST proxy).
- Render results using **`canonical_url`** as the permalink, not the API host URL.

### GA4

When results are shown, forward **`response.ga4_event`** to Measurement Protocol / `gtag` / dataLayer using your property’s conventions (this repo does not send events to Google on your behalf).

### SEO

Prefer indexing **WordPress permalinks** only; keep standalone API/HTML surfaces **noindex** or authenticated if needed to avoid duplicate URLs in search engines.

## Sample metadata (`alphabet-metadata.json`)

The file [`alphabet-metadata.json`](alphabet-metadata.json) references **Google’s public sample PDFs** in `gs://cloud-samples-data/...` for quick experiments. It is **third-party sample content**, not proprietary data. You can replace it with your own NDJSON lines pointing at your bucket.

## Cloud deployment

1. Connect the repo to **Cloud Build** ([GitHub trigger](https://cloud.google.com/build/docs/automating-builds/github/connect-repo-github)).
2. Review **`cloudbuild.yaml`**: image name **`vertex-ai-search-engine`**, Cloud Run service name, **region** (edit `asia-southeast1` if needed).
3. Ensure the **`Dockerfile`** build matches your frontend API origin if you bake static files into the backend.
4. For Cloud Run builds, **uncomment** the `StaticFiles` mount in `backend/main.py` so the built SPA is served.

### Service account roles (summary)

least-privilege combinations often include roles such as:

- Vertex AI Discovery / Search Agent Builder capabilities for search and ingest
- **Storage Object Viewer** / **Admin** on the documents bucket as required by your flow
- **Cloud Run Invoker** if applicable

Tune to your organization’s policies; see [Google IAM – service accounts](https://cloud.google.com/iam/docs/service-accounts-create).

## Contributing & contact

Issues and contributions: use your GitHub repository’s Issues/Pull Requests.

Questions for the maintainer: **muhammadmuazzain07@gmail.com**.

## Acknowledgements

- Built with **[FastAPI](https://fastapi.tiangolo.com/)**, **[React](https://react.dev/)**, and **[Google Cloud Vertex AI Search](https://cloud.google.com/generative-ai-app-builder)** APIs.
- Sample PDF metadata paths reference **Google Cloud public sample objects** (`cloud-samples-data`).
