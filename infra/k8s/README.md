# Kubernetes

There are no Kubernetes manifests in this repository yet. Docker Compose (`docker-compose.yml` at the repository root) is the supported way to run the services.

A Kubernetes setup would need a Deployment for the API and one for the worker, Services for the API, Redis and Postgres, and a ConfigMap and Secret for the variables listed in `docs/ARCHITECTURE.md`.
