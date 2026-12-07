# note-platform

A notes application with a React frontend, a FastAPI backend, and PostgreSQL. The application is intentionally small. The project is about how it is built and operated: container images, Docker Compose for local development, Kubernetes on Docker Desktop, and Prometheus and Grafana for metrics.

There is no authentication. Anyone who can reach the application can create and list notes.

## What it does

- `POST /notes` creates a note
- `GET /notes` lists every note
- The interface is a form and a list of the notes already stored

FastAPI serves interactive API documentation at `/docs` on the backend. The backend also exposes `GET /health` and `GET /metrics`.

## Architecture

```mermaid
flowchart TB
  browser[Browser]
  ingress[Ingress]
  frontend[Frontend<br/>React, served by Nginx]
  backend[Backend<br/>FastAPI, two replicas]
  db[(PostgreSQL)]
  grafana[Grafana]
  prometheus[Prometheus]

  browser --> ingress
  ingress -->|"localhost"| frontend
  ingress -->|"grafana.localhost"| grafana
  frontend -->|"/notes"| backend
  backend --> db
  backend -->|"/metrics"| prometheus
  grafana --> prometheus
```

The browser talks only to the frontend. Nginx serves the built React application and proxies `/notes` to the backend, so the interface and the API share one origin. The backend is the only process that connects to PostgreSQL.

On Kubernetes, the database password and `DATABASE_URL` live in a Secret named `postgres`. That Secret is created in the cluster and is not stored in the repository. Postgres data is stored on a persistent volume, so it survives a pod restart. Notes are stored in Postgres, so either backend replica can serve a request.

Prometheus scrapes `/metrics` on each backend pod. Grafana reads Prometheus. The public Ingress does not expose `/metrics`.

Docker Compose runs the frontend, backend, and Postgres on the local machine, without Ingress, Prometheus, or Grafana.

## Kubernetes layers

Everything below the Ingress lives in the `note-platform` namespace. The ingress controller itself runs in `ingress-nginx`.

```mermaid
flowchart TB
  ingress["Ingress<br/>localhost and grafana.localhost"]
  services["Services<br/>frontend, backend, db, prometheus, grafana"]
  workloads["Workloads<br/>Deployments and the Postgres StatefulSet"]
  pods["Pods"]
  config["Secret postgres<br/>ConfigMaps for Prometheus and Grafana"]
  disk["Persistent volume<br/>data-postgres-0"]

  ingress --> services
  services --> workloads
  workloads --> pods
  config --> pods
  disk --> pods
```

A request hits an Ingress rule, which selects a Service. The Service selects pods from a Deployment or the StatefulSet. The `postgres` Secret supplies database settings to the Postgres and backend pods. Only `postgres-0` mounts the volume.

## Tech stack

| Layer | Tool |
|---|---|
| Backend | FastAPI (Python 3.11) |
| Database | PostgreSQL 16 |
| Frontend | React, served by Nginx |
| Local runtime | Docker, Docker Compose |
| Cluster | Kubernetes in Docker Desktop |
| Ingress | ingress-nginx |
| Metrics | Prometheus, Grafana |
| CI | GitHub Actions |

## Repository layout

```
├── backend/                 # FastAPI app, tests, and Dockerfile
├── frontend/                # React app, Dockerfile, and nginx.conf
├── k8s/                     # Kubernetes manifests
│   ├── namespaces.yaml
│   ├── postgres.yaml        # StatefulSet and Service db
│   ├── backend.yaml         # Deployment and Service, 2 replicas
│   ├── frontend.yaml        # Deployment and Service, 2 replicas
│   ├── ingress.yaml         # localhost -> frontend
│   ├── prometheus.yaml      # scrape config, Deployment, and Service
│   └── grafana.yaml         # Grafana, datasource, and grafana.localhost
├── .github/workflows/ci.yml # tests and image builds
├── docker-compose.yaml
└── README.md
```

Both application images are multi-stage builds. Node compiles the React app, then Nginx serves the static files. The backend installs Python dependencies in a builder stage, then copies them into a smaller runtime image. Compose starts Postgres with a healthcheck so the backend waits until the database accepts connections, and it mounts a volume so database files survive `docker compose down`.

Every application pod has readiness and liveness probes, plus resource requests and limits. The backend Deployment runs two replicas.

## Observability

The backend uses `prometheus-fastapi-instrumentator` to publish request count, latency, and status code at `/metrics`. Prometheus runs in the `note-platform` namespace and discovers the two backend pods by label, so each replica is scraped. Grafana is provisioned with Prometheus as its default datasource.

In Grafana, open **Explore** and query `up` or `http_requests_total`. `up` is `1` when a backend scrape succeeded. Kubernetes pod phase and restart counts are not exported. Use `kubectl get pods -n note-platform` for those.

## CI

`.github/workflows/ci.yml` runs on every push and pull request. The two jobs start together. Neither job deploys to the cluster.

```mermaid
flowchart TB
  trigger["Push or pull request"]
  test["Job: test"]
  build["Job: build"]
  pg["PostgreSQL 16 service<br/>database notes_test"]
  pytest["pytest"]
  backendImage["Image note-platform-backend"]
  frontendImage["Image note-platform-frontend"]

  trigger --> test
  trigger --> build
  test --> pg
  pg --> pytest
  build --> backendImage
  build --> frontendImage
```

`test` checks out the repository, installs Python 3.11 and the backend requirements, and runs `pytest` against the Postgres service. `build` checks out the repository and builds both images. The images stay on the GitHub runner.

## Prerequisites

```bash
brew install --cask docker     # Docker Desktop, including kubectl
brew install node python       # to work on the app outside containers
```

Enable Kubernetes in Docker Desktop under **Settings**, then **Kubernetes**, and leave it enabled. `kubectl` comes with Docker Desktop. Resetting the cluster, or turning Kubernetes off, deletes the namespace, the Secret, and the Postgres volume.

## Running it

### Docker Compose

From the repository root:

```bash
docker compose up --build
```

- App: http://localhost:3000
- API docs: http://localhost:8000/docs

### Kubernetes

From the repository root, with Kubernetes enabled, build the images named in the manifests:

```bash
docker build -t note-platform-backend:metrics ./backend
docker build -t note-platform-frontend:latest ./frontend
```

Install the NGINX ingress controller once per cluster. This manifest is upstream. It is not part of this repository.

```bash
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.15.1/deploy/static/provider/cloud/deploy.yaml
kubectl get pods -n ingress-nginx
```

Wait until `ingress-nginx-controller` is `1/1` and `Running`.

Create the namespace, then the Secret the Postgres and backend pods read:

```bash
kubectl apply -f k8s/namespaces.yaml

kubectl create secret generic postgres \
  --namespace note-platform \
  --from-literal=POSTGRES_USER=notes \
  --from-literal=POSTGRES_PASSWORD=notes \
  --from-literal=POSTGRES_DB=notes \
  --from-literal=DATABASE_URL=postgresql+psycopg://notes:notes@db:5432/notes
```

Apply the manifests and wait until every pod is `1/1` and `Running`:

```bash
kubectl apply -f k8s/
kubectl get pods -n note-platform
```

- Notes: http://localhost
- Grafana: http://grafana.localhost (`admin` / `admin`)

Open `localhost`, not `127.0.0.1`. The Ingress matches the hostname `localhost`. On the first deploy, a backend pod may restart once if it starts before Postgres is accepting connections. The next start succeeds.

API docs stay on the backend Service. Forward them to the machine when you need them:

```bash
kubectl port-forward -n note-platform svc/backend 8000:8000
```

Then open http://localhost:8000/docs.

## Author

Jad Issa — [GitHub](https://github.com/jadkissa) · [LinkedIn](https://linkedin.com/in/jadkissa)
