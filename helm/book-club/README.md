# Book Club Helm Chart

This Helm chart deploys the Book Club application to Kubernetes.

## Prerequisites

- Kubernetes 1.19+
- Helm 3.0+
- Ingress controller (nginx recommended)
- Cert-manager (for TLS certificates)

## Installation

### Quick Install

```bash
helm install book-club . --namespace book-club --create-namespace
```

### Custom Values

```bash
helm install book-club . \
  --namespace book-club \
  --create-namespace \
  --set image.registry=harbor.example.com \
  --set image.tag=v1.0.0 \
  --set ingress.hosts[0].host=bookclub.example.com
```

### Using Custom Values File

```bash
helm install book-club . \
  --namespace book-club \
  --create-namespace \
  --values custom-values.yaml
```

## Configuration

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `image.registry` | Harbor registry URL | `harbor.example.com` |
| `image.project` | Harbor project name | `book-club` |
| `image.tag` | Image tag to deploy | `latest` |
| `backend.replicaCount` | Number of backend replicas | `2` |
| `frontend.replicaCount` | Number of frontend replicas | `2` |
| `postgres.enabled` | Deploy PostgreSQL | `true` |
| `postgres.storage` | PostgreSQL storage size | `10Gi` |
| `ingress.enabled` | Enable ingress | `true` |
| `ingress.className` | Ingress class | `nginx` |
| `secrets.create` | Create `book-club-secrets` from values | `true` |

### Example Custom Values

```yaml
image:
  registry: harbor.mycompany.com
  tag: v1.2.3

backend:
  replicaCount: 3
  resources:
    limits:
      cpu: 1000m
      memory: 1Gi

ingress:
  hosts:
    - host: bookclub.mycompany.com
      paths:
        - path: /api
          pathType: Prefix
          backend: backend
        - path: /
          pathType: Prefix
          backend: frontend
  tls:
    - secretName: bookclub-tls
      hosts:
        - bookclub.mycompany.com

secrets:
  postgresPassword: ${POSTGRES_PASSWORD}
  secretKey: ${DJANGO_SECRET_KEY}
```

## Upgrading

```bash
helm upgrade book-club . --namespace book-club
```

## Uninstalling

```bash
helm uninstall book-club --namespace book-club
```

## Secrets

The backend and PostgreSQL consume a Kubernetes Secret named `book-club-secrets`
with keys `database-url`, `postgres-password` and `SECRET_KEY`.

By default the chart creates this Secret from the `secrets.*` values
(`secrets.create=true`). The defaults are dev-only placeholders — override them
for real deployments:

```bash
helm install book-club . \
  --namespace book-club \
  --set secrets.postgresPassword="$POSTGRES_PASSWORD" \
  --set secrets.secretKey="$DJANGO_SECRET_KEY"
```

Never commit real secrets to git. For production and GitOps setups provision
the Secret externally (sealed secrets, External Secrets Operator or
`kubectl create secret`) and disable the in-chart one:

```yaml
secrets:
  create: false
```

```bash
kubectl create secret generic book-club-secrets \
  --namespace book-club \
  --from-literal=database-url='postgres://user:pass@host:5432/db' \
  --from-literal=postgres-password="$POSTGRES_PASSWORD" \
  --from-literal=SECRET_KEY="$DJANGO_SECRET_KEY"
```

## Troubleshooting

### Check Pod Status

```bash
kubectl get pods -n book-club
```

### View Logs

```bash
# Backend logs
kubectl logs -n book-club -l app.kubernetes.io/component=backend

# Frontend logs
kubectl logs -n book-club -l app.kubernetes.io/component=frontend

# PostgreSQL logs
kubectl logs -n book-club -l app.kubernetes.io/component=postgres
```

### Check Secrets

```bash
kubectl get secrets -n book-club
kubectl describe secret book-club-secrets -n book-club
```

### Test Connectivity

```bash
# Port forward to backend
kubectl port-forward -n book-club svc/book-club-backend 8000:8000

# Port forward to frontend
kubectl port-forward -n book-club svc/book-club-frontend 8080:80
```
