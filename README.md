# note-platform

A small notes app: a React frontend, a FastAPI backend, and PostgreSQL. The app itself is simple on purpose. The interesting part is how it is packaged and run — Docker images, Docker Compose for local development, Kubernetes for the cluster, and GitHub Actions to build and deploy it.

There is no authentication. Anyone who can reach the app can create and list notes.

## What it does

- `POST /notes` creates a note
- `GET /notes` lists every note
- The UI is a form to add a note and a list of the notes already stored

Interactive API docs are served by FastAPI at `/docs`.

## Architecture

```
Browser
   │
   ▼
Ingress ──► Frontend (React, served by Nginx)
   │
   └─────► Backend (FastAPI) ──► PostgreSQL (persistent volume)
```

The browser talks to the frontend. Nginx serves the built React app and proxies `/api` to the backend, so the UI does not call the API on a separate origin. The backend is the only service that talks to PostgreSQL. The database password lives in a Kubernetes Secret; other settings live in a ConfigMap. Postgres data is stored on a persistent volume, so it survives a pod restart.

Locally, Docker Compose runs the same three processes without the ingress.

## Tech stack

| Layer | Tool |
|---|---|
| Backend | FastAPI (Python) |
| Database | PostgreSQL |
| Frontend | React, served by Nginx |
| Local runtime | Docker, Docker Compose |
| Cluster | Kubernetes (kind or minikube) on macOS |
| CI/CD | GitHub Actions |

## Repository layout

```
├── backend/                 # FastAPI app and its Dockerfile
├── frontend/                # React app, Dockerfile, and nginx.conf
├── k8s/                     # Kubernetes manifests
├── .github/workflows/       # CI and deploy workflows
├── docker-compose.yml       # backend, frontend, and Postgres for local use
└── README.md
```

The frontend image is a multi-stage build: Node compiles the app, then Nginx serves the static files. The backend image is a single Python image. Compose starts Postgres with a healthcheck so the backend waits until the database accepts connections, and it mounts a volume so database files survive `docker compose down`.

Kubernetes manifests cover:

- Postgres as a StatefulSet (or Deployment), with a PersistentVolumeClaim and a Service
- Backend and frontend Deployments and Services
- A Secret for the database password and a ConfigMap for settings
- An Ingress so the app is reachable from the browser
- Readiness and liveness probes, plus resource requests and limits, on the app pods

The backend Deployment is meant to run more than one replica. Notes are stored in Postgres, so any replica can serve a request.

## CI/CD

Workflows live in `.github/workflows/`.

`ci.yml` runs on every push and pull request. It runs the backend tests and builds the backend and frontend images. It does not deploy.

`deploy.yml` runs after those images build successfully on the main branch. It pushes them to a container registry and applies the manifests in `k8s/`.

## Prerequisites

```bash
brew install --cask docker     # Docker Desktop
brew install kubectl kind      # or: brew install minikube
brew install node python
```

## Running it

### Docker Compose

From the repository root:

```bash
docker compose up --build
```

- App: http://localhost:3000
- API docs: http://localhost:8000/docs

### Kubernetes

Create a local cluster, load the images you just built into it, then:

```bash
kubectl apply -f k8s/
kubectl get pods
```

Open the app through the Ingress address once the pods are ready.

## Author

Jad Issa — [GitHub](https://github.com/jadkissa) · [LinkedIn](https://linkedin.com/in/jadkissa)
