# K8s MLOps Deployment

End-to-end MLOps on a local Kubernetes cluster: infrastructure as code, an automated
Kubeflow training pipeline, an MLflow Model Registry, a load-balanced model server and Jenkins CI/CD.

```
Terraform → Minikube → Jenkins → MLflow → Load balancer (NGINX)
                                   ↓
                                  K8s
```

| Phase | Tooling | Folder |
|---|---|---|
| 1–2. Infrastructure as Code | Terraform (minikube + kubernetes providers) | `infra/` |
| 3. Cluster + Kubeflow Pipelines | minikube, `kubectl apply -k` | `k8s/kubeflow/` |
| 4. ML pipeline (Iris) | Kubeflow Pipelines SDK 2.18 | `pipeline/` |
| 5. Model registry | MLflow 2.22 Model Registry (Staging → Production) | `k8s/mlflow/` |
| 6–7. Serving | MLflow model server, Deployment with 3 replicas, NGINX Ingress | `k8s/serving/` |
| CI/CD | Jenkins (Docker) + `Jenkinsfile` | `jenkins/`, `Jenkinsfile` |
| Report | PDF with PowerShell / UI screenshots of every step | `docs/report/` |

## Environment

- Windows 10, Docker Desktop (WSL2), 4 cores / 8 GB RAM
- Terraform 1.17, minikube 1.39, kubectl 1.36, Python 3.10, Kubernetes 1.34

> Windows blocks `.ps1` scripts by default. Run the scripts with
> `powershell -ExecutionPolicy Bypass -File <script>` (only for that one process).

## 1–2. Provision the cluster with Terraform

```powershell
cd infra
terraform init
terraform validate
terraform plan -out tfplan
terraform apply tfplan
```

Terraform creates a minikube cluster `mlops` (Docker driver, 4 CPU, 4.5 GB, addons `ingress`,
`metrics-server`, storage), the namespaces `mlflow`, `model-serving`, `jenkins` and the PVC `mlflow-data`.

## 3. Kubeflow Pipelines (standalone 2.18.3)

```powershell
kubectl apply -k k8s/kubeflow/cluster-scoped
kubectl wait --for condition=established --timeout=120s crd/applications.app.k8s.io
kubectl apply -k k8s/kubeflow
kubectl get pods -n kubeflow
```

Port-forwards for all UIs (KFP 8080, MLflow 5000, NGINX ingress 8081), restarted automatically:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\port-forwards.ps1
```

## 4. Iris pipeline

```powershell
python -m venv .venv; .\.venv\Scripts\pip install kfp==2.18.3 mlflow-skinny==2.22.2
.\.venv\Scripts\python.exe pipeline\iris_pipeline.py          # compile -> pipeline/iris_pipeline.yaml
.\.venv\Scripts\python.exe pipeline\run_pipeline.py --wait     # upload, experiment, run
powershell -ExecutionPolicy Bypass -File pipeline\fetch_artifacts.ps1 <run-id>
```

Components: load + preprocess → train (StandardScaler + RandomForest) → evaluate (accuracy, F1,
confusion matrix) → register in MLflow (only if `register=True` and accuracy ≥ 0.9).

## 5. MLflow Model Registry

```powershell
kubectl apply -k k8s/mlflow
.\.venv\Scripts\python.exe pipeline\run_pipeline.py --register --wait
.\.venv\Scripts\python.exe pipeline\show_registry.py
```

The register step logs the model, registers `iris-classifier` and moves the new version
None → Staging → Production (older Production versions are archived).

## 6–7. Serving with 3 replicas behind NGINX

```powershell
kubectl apply -k k8s/serving
kubectl get deployment,replicaset,pods -n model-serving -o wide
powershell -ExecutionPolicy Bypass -File scripts\test_load_balancing.ps1 -Requests 30
```

Test the API with Postman: import `docs/iris-model.postman_collection.json`
(`POST http://localhost:8081/invocations` → `{"predictions": [0, 1, 2]}`).

Each pod runs `mlflow models serve -m models:/iris-classifier/Production`. The Ingress (class `nginx`)
balances requests round robin over the 3 pods; the test script counts requests per pod from the
NGINX access log.

## CI/CD with Jenkins

```powershell
powershell -ExecutionPolicy Bypass -File scripts\jenkins.ps1    # build image + start container
```

Jenkins runs in Docker (`mlops-jenkins`, http://localhost:8090, bound to this computer only, no
login: local demo) on the minikube Docker network. The job `iris-mlops-cicd` is created from the
`Jenkinsfile` at start-up. Stages:

1. **Checkout** – project files (with the code on GitHub: `checkout scm`)
2. **Validate** – `terraform fmt/validate`, Kustomize render + server dry-run, Python syntax
3. **Compile pipeline** – KFP SDK → `iris_pipeline.yaml` (archived as build artifact)
4. **Start Kubeflow** – scale the Kubeflow core services up
5. **Train, evaluate & register** – Kubeflow run; MLflow registration, Staging → Production
6. **Model registry** – print the registry state
7. **Stop Kubeflow** – free memory again
8. **Deploy model** – rolling restart of the 3 replicas so they load the new Production model
9. **Smoke test via NGINX** – predictions through the load balancer must be correct

## Resource notes (8 GB laptop)

Kubeflow, MLflow and three model replicas do not all fit at once. Kubeflow is scaled to 0 when no
pipeline runs (`kubectl scale deployment --all -n kubeflow --replicas=0`); Jenkins scales it up
only for the training stage and runs the model server with 1 replica meanwhile.
