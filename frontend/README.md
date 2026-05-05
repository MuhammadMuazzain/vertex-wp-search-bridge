# Frontend — Vertex AI Search Engine

This folder hosts the **React** (Create React App) demo UI for [Muhammad Muazzain](mailto:muhammadmuazzain07@gmail.com)’s **Vertex AI Search Engine** project. Project-wide setup, GCP configuration, WordPress/API notes, and license live in the **repository root [`README.md`](../README.md)**.

## Scripts

From this directory:

| Command | Description |
|---------|-------------|
| `npm start` | Dev server ([http://localhost:3000](http://localhost:3000)) |
| `npm test` | Tests |
| `npm run build` | Production bundle into `build/` |

The production build is copied into the backend static directory by the root **`Dockerfile`** for Cloud Run.

## API base URL

Edit [`src/api/backend.js`](src/api/backend.js) if your FastAPI backend is not at `http://localhost:8000`.
