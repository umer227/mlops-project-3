"""Content of the assignment report. build_report.py turns this into DOCX + PDF.

Each section = Heading 1. Each step = Heading 2 with optional commands,
screenshots (files in docs/screenshots) and an explanation.
"""

COVER = {
    "title": "MLOps Project 3: K8s Cluster Deployment",
    "rows": [
        ("University", "The University of Lahore"),
        ("Subject", "MLOps (CS02125)"),
        ("Instructor", "M. Sikandar Hayat"),
        ("Student Name", "M. Umer"),
        ("SAP ID", "70154603"),
        ("GitHub Repository", "https://github.com/umer227/mlops-project-3"),
        ("Submission Date", "13-12-2026"),
    ],
}

INTRO = (
    "Environment: Windows 10 Pro, Windows PowerShell, Docker Desktop (WSL2 backend), "
    "4 CPU cores / 8 GB RAM. Minikube uses Docker as its driver. All commands in this "
    "report were run in Windows PowerShell; command figures are screenshots of the actual "
    "PowerShell windows, and the Kubeflow, MLflow and Jenkins figures are screenshots of their web UIs."
)

WORKFLOW = "Terraform  →  Minikube  →  Jenkins  →  MLflow  →  K8s Deployment  →  NGINX Load Balancer"

SECTIONS = [
    {
        "title": "Part 1: Terraform Setup (Steps 1.1 – 1.4)",
        "steps": [
            {
                "title": "Step 1.1: Verify Terraform and the other tools",
                "commands": [
                    "terraform version",
                    "minikube version",
                    "kubectl version --client",
                    "docker --version",
                ],
                "figures": [("fig01_tool_versions.png", "Terraform, Minikube, kubectl and Docker installed")],
                "explanation": (
                    "Terraform was installed with winget (winget install Hashicorp.Terraform). "
                    "'terraform version' confirms that Terraform v1.17.3 is available on Windows (amd64). "
                    "'minikube version' shows Minikube v1.39.0, which will run the local Kubernetes cluster. "
                    "'kubectl version --client' shows the kubectl client (v1.36.1) used to talk to the cluster, "
                    "and 'docker --version' confirms Docker, which Minikube uses as its driver."
                ),
            },
            {
                "title": "Step 1.2 – 1.3: Create the infra project and Terraform files",
                "commands": [
                    "mkdir D:\\k8s-mlops-project\\infra",
                    "Get-ChildItem infra -Filter *.tf | Select-Object Name, Length, LastWriteTime",
                ],
                "figures": [("fig02_project_files.png", "Terraform files inside the infra directory")],
                "explanation": (
                    "A dedicated 'infra' directory was created for the infrastructure code. It contains "
                    "'providers.tf' (which providers Terraform uses and how they connect), 'variables.tf' "
                    "(input variables such as cluster name, CPUs, memory and namespaces), 'main.tf' (the "
                    "actual resources) and 'outputs.tf' (values printed after apply). Keeping these in "
                    "separate files makes the configuration easier to read and maintain."
                ),
            },
            {
                "title": "Step 1.4: Initialise Terraform",
                "commands": ["cd infra", "terraform init"],
                "figures": [("fig03_terraform_init.png", "terraform init downloads the minikube and kubernetes providers")],
                "explanation": (
                    "'terraform init' prepares the working directory. It reads the required_providers block "
                    "and downloads the provider plugins: scott-the-programmer/minikube (v0.8.1), which creates "
                    "the Minikube cluster, and hashicorp/kubernetes (v3.6.0), which creates objects inside the "
                    "cluster. The exact versions are recorded in '.terraform.lock.hcl' so that the same versions "
                    "are used every time."
                ),
            },
        ],
    },
    {
        "title": "Part 2: Provision the Kubernetes Cluster with Terraform (Steps 2.1 – 2.4)",
        "steps": [
            {
                "title": "Step 2.1: Provider configuration (providers.tf)",
                "code_file": "infra/providers.tf",
                "explanation": (
                    "The 'terraform' block pins the Terraform version and the two providers. The 'minikube' "
                    "provider creates the local cluster. The 'kubernetes' provider is configured from the "
                    "outputs of the cluster resource (host, client certificate, client key and CA certificate), "
                    "so it automatically connects to the cluster that Terraform has just created."
                ),
            },
            {
                "title": "Step 2.2: Resources: cluster, namespaces and storage (main.tf)",
                "code_file": "infra/main.tf",
                "explanation": (
                    "'minikube_cluster' creates the Kubernetes cluster (control plane and node) using the Docker "
                    "driver with 4 CPUs and 4.5 GB RAM, and enables the 'ingress' addon (NGINX Ingress controller, "
                    "used later for load balancing) and 'metrics-server'. Because this is a local setup, no cloud "
                    "VPC is needed; Minikube creates its own Docker network. 'kubernetes_namespace_v1' creates "
                    "separate namespaces for MLflow, model serving and Jenkins. 'kubernetes_persistent_volume_claim_v1' "
                    "requests 5 GiB of block storage for MLflow's database and model artifacts."
                ),
            },
            {
                "title": "Step 2.3: Validate the configuration",
                "commands": ["terraform fmt -check", "terraform validate"],
                "figures": [("fig04_terraform_validate.png", "Configuration formatted and valid")],
                "explanation": (
                    "'terraform fmt -check' verifies that all files follow Terraform's standard formatting (no "
                    "output means nothing needs to change). 'terraform validate' checks the syntax and internal "
                    "consistency of the configuration, such as resource references and argument types, without "
                    "contacting any infrastructure."
                ),
            },
            {
                "title": "Step 2.4 (a): terraform plan",
                "commands": ["terraform plan -out tfplan", "terraform show tfplan"],
                "figures": [("fig05_terraform_plan.png", "Execution plan: 5 resources to add")],
                "explanation": (
                    "'terraform plan' compares the configuration with the current state and shows what will be "
                    "created. The plan contains 5 resources: the Minikube cluster, three namespaces and the MLflow "
                    "persistent volume claim. Saving the plan with '-out tfplan' guarantees that 'terraform apply' "
                    "performs exactly these reviewed changes."
                ),
            },
            {
                "title": "Step 2.4 (b): terraform apply",
                "commands": ["terraform apply tfplan", "terraform state list", "terraform output"],
                "figures": [("fig06_terraform_state.png", "Resources recorded in Terraform state and outputs")],
                "explanation": (
                    "'terraform apply tfplan' created the cluster (about 5 minutes on first run) and then the "
                    "namespaces and storage, finishing with 'Apply complete! Resources: 5 added'. 'terraform state "
                    "list' shows the five resources Terraform now manages, and 'terraform output' prints the "
                    "cluster name, API server endpoint and namespaces."
                ),
            },
        ],
    },
    {
        "title": "Part 3: Minikube Cluster and Kubeflow Pipelines (Steps 3.1 – 3.4)",
        "steps": [
            {
                "title": "Step 3.1: Installation method: Minikube cluster status",
                "commands": ["minikube status -p mlops", "kubectl get nodes -o wide"],
                "figures": [("fig07_cluster_status.png", "Minikube running and node in Ready state")],
                "explanation": (
                    "'minikube status -p mlops' shows that the host, kubelet and API server of the 'mlops' cluster "
                    "are running and kubectl is configured for it. 'kubectl get nodes -o wide' lists the node in "
                    "the Ready state with Kubernetes v1.34.0, its internal IP and the Docker container runtime."
                ),
            },
            {
                "title": "Step 3.1 (cont.): Namespaces, storage and NGINX Ingress",
                "commands": [
                    "kubectl get namespaces",
                    "kubectl get pvc -n mlflow",
                    "kubectl get pods -n ingress-nginx",
                ],
                "figures": [("fig08_namespaces_storage.png", "Namespaces created, PVC bound, NGINX Ingress running")],
                "explanation": (
                    "The namespaces 'jenkins', 'mlflow' and 'model-serving' created by Terraform are Active. The "
                    "'mlflow-data' persistent volume claim is Bound to a 5Gi volume from the 'standard' storage "
                    "class. The 'ingress-nginx-controller' pod is Running, so the NGINX Ingress controller is "
                    "ready to load-balance traffic to the model later."
                ),
            },
            {
                "title": "Step 3.2: Install Kubeflow Pipelines with kubectl apply -k",
                "code_file": "k8s/kubeflow/kustomization.yaml",
                "commands": [
                    "kubectl apply -k k8s/kubeflow/cluster-scoped",
                    "kubectl wait --for condition=established --timeout=60s crd/applications.app.k8s.io",
                    "kubectl apply -k k8s/kubeflow",
                ],
                "figures": [
                    ("fig09_kfp_cluster_scoped.png", "Cluster-scoped resources: kubeflow namespace and CRDs created"),
                    ("fig10_kfp_install.png", "Kubeflow Pipelines services, deployments and storage created"),
                ],
                "explanation": (
                    "Full Kubeflow needs about 16 GB of RAM, so the standalone Kubeflow Pipelines (KFP 2.18.3) "
                    "distribution is installed, which contains everything needed for steps 4.1 - 4.7. The "
                    "installation is done with Kustomize ('kubectl apply -k'). The first command installs the "
                    "cluster-scoped resources: the 'kubeflow' namespace, the Custom Resource Definitions for Argo "
                    "Workflows (which execute pipeline steps) and the cluster roles. 'kubectl wait' waits until the "
                    "CRDs are registered. The second command installs the platform-agnostic environment: the KFP "
                    "API server, UI, ML Metadata, cache server, Argo workflow controller, MySQL (metadata database) "
                    "and SeaweedFS (S3-compatible artifact store). The repository's kustomization files pin the "
                    "upstream manifests to tag 2.18.3."
                ),
            },
            {
                "title": "Step 3.3: Wait until all pods are Running",
                "commands": ["kubectl get pods -n kubeflow"],
                "figures": [("fig11_kfp_pods_running.png", "All Kubeflow Pipelines pods Running")],
                "explanation": (
                    "'kubectl get pods -n kubeflow' lists the pods of the installation. All deployments reached "
                    "1/1 Running; the 'ml-pipeline-ui-signing-key-init' pod is a one-time Job and shows Completed. "
                    "Problem faced: on the first attempt this Job failed because it has a 5-minute deadline "
                    "(activeDeadlineSeconds: 300) and downloading the kfp-frontend image took longer on a slow "
                    "connection. Solution: once the image was cached, the Job was deleted and re-created with "
                    "'kubectl apply -k k8s/kubeflow', after which it completed in a few seconds and the UI started."
                ),
            },
            {
                "title": "Step 3.4: Access the Kubeflow Pipelines UI (port-forward)",
                "commands": ["kubectl port-forward -n kubeflow svc/ml-pipeline-ui 8080:80"],
                "figures": [("fig12_kfp_ui_home.png", "Kubeflow Pipelines UI (v2.18.3) at http://localhost:8080")],
                "explanation": (
                    "'kubectl port-forward' opens a tunnel from port 8080 on the laptop to port 80 of the "
                    "'ml-pipeline-ui' Service inside the cluster, so the UI and the KFP REST API are available at "
                    "http://localhost:8080. The screenshot shows the Pipelines page of KFP version 2.18.3."
                ),
            },
        ],
    },
    {
        "title": "Part 4: ML Pipeline and Model Training (Steps 4.1 – 4.7)",
        "steps": [
            {
                "title": "Step 4.1 – 4.2: Iris classification pipeline components",
                "code_file": "pipeline/iris_pipeline.py",
                "explanation": (
                    "The Iris dataset (150 flowers, 4 numeric features, 3 classes) was chosen as a simple ML "
                    "example. The pipeline is written with the Kubeflow Pipelines SDK as Python function-based "
                    "components; each component runs in its own container (python:3.10-slim with pandas and "
                    "scikit-learn). Component A loads the data, removes missing/duplicate rows and makes a "
                    "stratified 80/20 train/test split (Dataset artifacts). Component B trains a StandardScaler + "
                    "RandomForest model and saves it with joblib (Model artifact) together with the training "
                    "accuracy (Metrics). Component C evaluates the model on the test set and logs accuracy, macro "
                    "F1 and a confusion matrix. Component D (used in Part 5) registers the model in MLflow only "
                    "when registration is enabled and the accuracy passes the quality gate. Data flows between "
                    "the steps as artifacts, which defines the order A -> B -> C (-> D)."
                ),
            },
            {
                "title": "Step 4.3: Compile the pipeline to YAML",
                "commands": [
                    "python -m venv .venv ; .\\.venv\\Scripts\\pip install kfp==2.18.3",
                    ".\\.venv\\Scripts\\python.exe pipeline\\iris_pipeline.py",
                ],
                "figures": [("fig13_compile_pipeline.png", "Pipeline compiled to iris_pipeline.yaml")],
                "explanation": (
                    "The KFP SDK (version 2.18.3, matching the backend) is installed in a Python 3.10 virtual "
                    "environment. Running the script calls 'compiler.Compiler().compile()', which converts the "
                    "Python pipeline definition into an IR YAML file ('iris_pipeline.yaml') that describes every "
                    "component, its container image, inputs, outputs and the DAG between them."
                ),
            },
            {
                "title": "Step 4.4 – 4.5: Upload the pipeline, create an experiment and run it",
                "code_file": "pipeline/run_pipeline.py",
                "commands": [".\\.venv\\Scripts\\python.exe pipeline\\run_pipeline.py --wait"],
                "figures": [
                    ("fig14_upload_and_run.png", "Pipeline uploaded, experiment created, run SUCCEEDED"),
                    ("fig15_kfp_experiment.png", "Experiment 'iris-experiment' with the successful run"),
                ],
                "explanation": (
                    "'run_pipeline.py' uses 'kfp.Client' (connected through the port-forward) to upload the "
                    "compiled YAML as the pipeline 'iris-classification-pipeline', create the experiment "
                    "'iris-experiment' and start a run with the parameters test_size=0.2, n_estimators=100 and "
                    "max_depth=5. With '--wait' the script polls the API until the run finishes; it ended with "
                    "state SUCCEEDED after about 9.5 minutes (most of the time is spent installing Python packages "
                    "in each step container). The urllib3 warnings are automatic retries of the status polling "
                    "when the port-forward connection was briefly reset; they did not affect the run."
                ),
            },
            {
                "title": "Step 4.6: Monitor the run",
                "figures": [("fig16_kfp_run_graph.png", "Run graph: A, B and C succeeded; registration branch skipped")],
                "explanation": (
                    "The run graph in the Kubeflow UI shows each step with a green check mark: 'A. Load & "
                    "preprocess data', 'B. Train model' and 'C. Evaluate model'. The orange boxes are the artifacts "
                    "passed between steps (train_data, test_data, model, train_metrics, metrics, confusion). The "
                    "'condition-1' block contains step D, which was skipped in this run because registration was "
                    "disabled (register=False); it is used in Part 5."
                ),
            },
            {
                "title": "Step 4.7: Capture output artifacts (model file and metrics)",
                "commands": [".\\pipeline\\fetch_artifacts.ps1"],
                "figures": [
                    ("fig17_kfp_artifacts.png", "Artifacts stored by Kubeflow Pipelines"),
                    ("fig18_fetch_artifacts.png", "Model file and metrics downloaded from the run"),
                ],
                "explanation": (
                    "Kubeflow stores every artifact in the SeaweedFS object store (minio://mlpipeline/v2/artifacts/...) "
                    "and records it in ML Metadata. 'fetch_artifacts.ps1' finds the run's artifacts in the metadata "
                    "database, downloads the trained model ('model.joblib', 164 KB) through the KFP UI artifact "
                    "endpoint and writes the metrics to 'metrics.json'. Results: training accuracy 1.0, test "
                    "accuracy 0.9667 (29 of 30 test flowers correct) and macro F1-score 0.9666."
                ),
            },
        ],
    },
    {
        "title": "Part 5: Model Packaging and Registry with MLflow (Steps 5, 5.1 – 5.2)",
        "steps": [
            {
                "title": "Step 5 (a): Deploy the MLflow tracking server and Model Registry",
                "code_file": "k8s/mlflow/mlflow.yaml",
                "commands": [
                    "kubectl apply -k k8s/mlflow",
                    "kubectl rollout status deployment/mlflow -n mlflow --timeout=300s",
                    "kubectl get pods,svc,pvc -n mlflow",
                ],
                "figures": [("fig19_mlflow_deploy.png", "MLflow server running in the 'mlflow' namespace on the Terraform PVC")],
                "explanation": (
                    "MLflow 2.22.2 runs as a Deployment in the 'mlflow' namespace that Terraform created. It stores "
                    "experiments, runs and the Model Registry in a SQLite database and the model files in an "
                    "artifact directory, both on the 5Gi 'mlflow-data' persistent volume claim created by Terraform "
                    "in Part 2, so nothing is lost when the pod restarts. '--serve-artifacts' lets clients upload "
                    "and download models through the MLflow server itself. The ClusterIP Service gives the stable "
                    "in-cluster address http://mlflow.mlflow.svc.cluster.local:5000 used by the pipeline."
                ),
            },
            {
                "title": "Step 5 (b): Automate the ML workflow: register the model from the pipeline",
                "commands": [".\\.venv\\Scripts\\python.exe pipeline\\run_pipeline.py --register --version v2-mlflow-register --wait"],
                "figures": [("fig20_kfp_run_graph_register.png", "Automated workflow: preprocessing, training, evaluation and packaging/registration all succeeded")],
                "explanation": (
                    "The whole ML workflow is automated with Kubeflow: data preprocessing (A), model training (B), "
                    "model evaluation (C) and model packaging/registration (D). Step D is guarded by two conditions: "
                    "registration must be enabled (register=True) and the test accuracy must be at least 0.9 (quality "
                    "gate), so a weak model never reaches the registry. Step D packages the scikit-learn model in "
                    "MLflow format (with input/output signature and an input example) and logs it to MLflow. The "
                    "package versions in the pipeline (scikit-learn 1.7.1, pandas 2.3.2) were aligned with the MLflow "
                    "serving image so that the model loads correctly at serving time. Problems faced: the laptop ran "
                    "out of free memory during this run, the KFP UI was restarted by its liveness probe and the "
                    "port-forward dropped. Solutions: optional Kubeflow components were scaled to 0, the UI probe "
                    "timings were relaxed (kustomize patch), port-forwards are kept alive by scripts/port-forwards.ps1, "
                    "and run_pipeline.py now tolerates short API outages while waiting. The run itself was not affected "
                    "and finished with all four steps green."
                ),
            },
            {
                "title": "Step 5.1: Register the model in the MLflow Model Registry",
                "figures": [
                    ("fig23_mlflow_experiment.png", "MLflow experiment 'iris-kubeflow': run 'kfp-iris' linked to model iris-classifier v1"),
                    ("fig24_mlflow_registered_model.png", "Registered model 'iris-classifier' with Version 1 in stage Production"),
                ],
                "explanation": (
                    "'mlflow.sklearn.log_model(..., registered_model_name=\"iris-classifier\")' logs the parameters "
                    "(n_estimators, max_depth), the test accuracy and the model to the 'iris-kubeflow' experiment and "
                    "registers it in the Model Registry. The first registration creates the registered model "
                    "'iris-classifier' with Version 1; every later successful pipeline run adds a new version."
                ),
            },
            {
                "title": "Step 5.2: Transition the model stage: Staging -> Production",
                "commands": [
                    "kubectl logs -n kubeflow <register-step-pod> -c main | Select-String \"Registered|Staging|Production\"",
                    ".\\.venv\\Scripts\\python.exe pipeline\\show_registry.py",
                ],
                "figures": [
                    ("fig21_register_step_logs.png", "Pipeline step D log: Version 1 None -> Staging -> Production"),
                    ("fig22_mlflow_registry_cli.png", "Registry state: Version 1 in Production, serving URI models:/iris-classifier/Production"),
                    ("fig25_mlflow_model_version.png", "MLflow UI: Version 1, Stage Production, source run kfp-iris"),
                ],
                "explanation": (
                    "After registration, step D calls 'MlflowClient.transition_model_version_stage()' twice: first "
                    "None -> Staging, then Staging -> Production with 'archive_existing_versions=True', so any older "
                    "Production version is moved to Archived and exactly one version serves traffic. The log of the "
                    "register step shows both transitions, 'show_registry.py' lists the version, stage, run and "
                    "accuracy, and the MLflow UI shows Version 1 in stage Production. The serving deployment in Part 6 "
                    "loads 'models:/iris-classifier/Production', so promoting a new version and restarting the "
                    "deployment rolls out the new model. (MLflow 2.9+ recommends model aliases instead of stages; "
                    "stages are used here because the assignment asks for Staging -> Production, and the 'New model "
                    "registry UI' toggle was switched off in the UI so that the Stage column is visible.)"
                ),
            },
        ],
    },
    {
        "title": "Part 6: Model Deployment using MLflow Serving (Step 6.1)",
        "steps": [
            {
                "title": "Step 6.1: Free resources and deploy the MLflow model server",
                "code_file": "k8s/serving/deployment.yaml",
                "commands": [
                    "kubectl scale deployment --all -n kubeflow --replicas=0",
                    "kubectl apply -k k8s/serving",
                    "kubectl rollout status deployment/iris-model -n model-serving --timeout=600s",
                ],
                "figures": [("fig26_serving_deploy.png", "Model serving Deployment, Service and Ingress created and rolled out")],
                "explanation": (
                    "MLflow serving was chosen (instead of KServe, which additionally needs Knative and Istio). Each "
                    "pod runs the official MLflow image and the command 'mlflow models serve --model-uri "
                    "models:/iris-classifier/Production'; at start-up it asks the MLflow Model Registry (Part 5) which "
                    "version is in the Production stage, downloads that model and exposes the REST endpoints /ping, "
                    "/health and /invocations on port 8080. Because the training pipeline is finished, Kubeflow "
                    "Pipelines was scaled to 0 replicas first to free memory on the 8 GB laptop (its data stays on "
                    "its persistent volumes and it can be scaled up again). Problem faced: on the first rollout the "
                    "pods needed more than 2 minutes to load the model and the liveness probe restarted them once "
                    "(visible as the 'available' count going up and down). Solution: a startupProbe gives each pod up "
                    "to 5 minutes to start before liveness checks begin; the updated Deployment was rolled out with "
                    "a zero-downtime rolling update (maxUnavailable 1, maxSurge 1)."
                ),
            },
        ],
    },
    {
        "title": "Part 7: Kubernetes Deployment with ReplicaSet and NGINX Load Balancing (Steps 7.1 – 7.9)",
        "steps": [
            {
                "title": "Step 7.1: ReplicaSet with 3 replicas",
                "commands": [
                    "kubectl get deployment,replicaset -n model-serving",
                    "kubectl get pods -n model-serving -o wide",
                ],
                "figures": [("fig27_replicaset_pods.png", "Deployment 3/3, ReplicaSet with 3 ready pods, 0 restarts")],
                "explanation": (
                    "The Deployment requests 'replicas: 3' (within the required 3 - 5). Kubernetes creates a "
                    "ReplicaSet for every version of the pod template: 'iris-model-7b9cf8df7c' (current template, "
                    "3 desired / 3 ready) and the previous one scaled to 0 after the rolling update, which keeps the "
                    "rollback history. All three pods are Running and Ready with 0 restarts, each with its own pod IP."
                ),
            },
            {
                "title": "Step 7.1 (b): ReplicaSet self-healing",
                "commands": [
                    "kubectl delete pod iris-model-7b9cf8df7c-8bkgd -n model-serving --wait=false",
                    "kubectl get pods -n model-serving -o wide",
                ],
                "figures": [("fig28_replicaset_self_healing.png", "Deleted pod is Terminating and the ReplicaSet already created a replacement")],
                "explanation": (
                    "To show that the ReplicaSet maintains the desired number of replicas, one pod was deleted. "
                    "Within 5 seconds the ReplicaSet controller noticed only 2 matching pods and created a new pod "
                    "('...-s9rs2') to restore the count to 3, while the deleted pod was still Terminating."
                ),
            },
            {
                "title": "Step 7.8: Verify pod distribution",
                "commands": [
                    "kubectl get pods -n model-serving -o custom-columns=POD:.metadata.name,NODE:.spec.nodeName,POD-IP:.status.podIP,READY:.status.containerStatuses[0].ready,RESTARTS:.status.containerStatuses[0].restartCount",
                    "kubectl get endpointslices -n model-serving",
                ],
                "figures": [("fig30_service_ingress_endpoints.png", "Service, Ingress, endpoints of all 3 pods and NGINX access log")],
                "explanation": (
                    "The custom-columns output (Figure 27) and the EndpointSlice show the three replicas with "
                    "separate IPs (10.244.0.49, .51, .52), all registered as endpoints of the 'iris-model' Service. "
                    "The Deployment contains a topologySpreadConstraint (maxSkew 1 on kubernetes.io/hostname), so on "
                    "a multi-node cluster the scheduler spreads the replicas evenly across nodes. This laptop runs a "
                    "single Minikube node (a second node does not fit in 8 GB RAM), therefore all replicas are on "
                    "node 'mlops'; the distribution that matters for availability here is across independent pods, "
                    "and the next step shows that traffic is distributed evenly across them."
                ),
            },
            {
                "title": "Step 7.9: NGINX load balancing",
                "code_file": "k8s/serving/service-ingress.yaml",
                "commands": [
                    "powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\port-forwards.ps1",
                    "powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\test_load_balancing.ps1 -Requests 30",
                ],
                "figures": [("fig29_nginx_load_balancing.png", "Predictions through NGINX and requests per pod: 10 / 11 / 10")],
                "explanation": (
                    "The ClusterIP Service groups the three pods and the Ingress (class 'nginx', installed by the "
                    "Minikube ingress addon from Terraform) exposes them through the NGINX Ingress controller with "
                    "round-robin load balancing. The NGINX controller is reached on http://localhost:8081 through a "
                    "port-forward. The test script first sends a batch of three flowers and gets the correct classes "
                    "(setosa, versicolor, virginica), then sends 30 more requests. It reads NGINX's access log, where "
                    "every line contains the upstream pod address that served the request, and counts the requests "
                    "per pod: 10, 11 and 10 of the 31 requests. The raw log lines in Figure 29 show the round-robin "
                    "order .52 -> .49 -> .51 -> .52 -> .49 -> .51. The replacement pod from step 7.1 (b) received its "
                    "share immediately, which shows that the Service and NGINX pick up new pods automatically."
                ),
            },
        ],
    },
    {
        "title": "Part 8: CI/CD with Jenkins (Workflow: Terraform → Minikube → Jenkins → MLflow → Load balancer)",
        "steps": [
            {
                "title": "Step 8.1: Run Jenkins in Docker next to the Minikube cluster",
                "code_file": "jenkins/Dockerfile",
                "commands": [
                    "docker images mlops-jenkins",
                    "powershell -NoProfile -ExecutionPolicy Bypass -File scripts\\jenkins.ps1",
                ],
                "figures": [("fig31_jenkins_start.png", "Jenkins container started on the minikube Docker network; kubectl inside Jenkins reaches the cluster")],
                "explanation": (
                    "Jenkins (LTS 2.580.3) runs as the Docker container 'mlops-jenkins'. The image adds the tools the "
                    "pipeline needs: kubectl 1.34, Terraform 1.17, and a Python environment with the KFP SDK and the "
                    "MLflow client. The plugins (Pipeline, Stage View) are installed at image build time, and a "
                    "start-up Groovy script creates the job 'iris-mlops-cicd' from the project's Jenkinsfile, so no "
                    "manual clicking is needed. The container joins the 'mlops' Docker network of the Minikube node, "
                    "so it reaches the Kubernetes API at 192.168.49.2:8443 with a kubeconfig that is kept outside the "
                    "repository (it contains the client key). The UI listens only on 127.0.0.1:8090 because this "
                    "local demo has no login. Problem faced: the first start re-used an existing Docker volume "
                    "'jenkins_home' from an earlier project, which belongs to root, and Jenkins could not write to it. "
                    "Solution: this project uses its own volume 'mlops_jenkins_home'."
                ),
            },
            {
                "title": "Step 8.2: The Jenkinsfile: validate, train, register, deploy and test",
                "code_file": "Jenkinsfile",
                "figures": [("fig32_jenkins_stage_view.png", "Jenkins Stage View: build #1, all 9 stages successful (26 min)")],
                "explanation": (
                    "The declarative Jenkinsfile automates the whole workflow. Validate: 'terraform fmt -check' and "
                    "'terraform validate' for the infrastructure code, Kustomize rendering and a server-side dry-run "
                    "of the serving manifests, and a Python syntax check. Compile pipeline: the KFP SDK compiles the "
                    "pipeline to YAML, which is archived as a build artifact. Start Kubeflow: the Kubeflow core "
                    "services are scaled up (the model server runs with 1 replica meanwhile, because everything does "
                    "not fit into 8 GB RAM at once). Train, evaluate & register: a new pipeline version is uploaded "
                    "and run on Kubeflow; it trains, evaluates, registers the model in MLflow and promotes it Staging "
                    "→ Production. The build fails if the run does not succeed. Model registry: prints the registry "
                    "state. Stop Kubeflow: frees the memory again. Deploy model: applies the serving manifests and "
                    "restarts the 3 replicas with a rolling update, so they load the new Production model. Smoke "
                    "test: predictions through the NGINX Ingress must be correct, otherwise the build fails. If any "
                    "stage fails, a post action scales Kubeflow down and the model server back to 3 replicas."
                ),
            },
            {
                "title": "Step 8.3: Build result: new model version in Production and deployed",
                "commands": [
                    ".\\.venv\\Scripts\\python.exe pipeline\\show_registry.py",
                    "kubectl get replicaset -n model-serving",
                    "kubectl rollout history deployment/iris-model -n model-serving",
                ],
                "figures": [
                    ("fig33_jenkins_console.png", "Jenkins console: 3 new model pods, smoke test PASSED, Finished: SUCCESS"),
                    ("fig34_registry_after_cicd.png", "After the CI/CD build: version 2 in Production, version 1 Archived, new ReplicaSet with 3 pods"),
                    ("fig35_mlflow_versions_after_cicd.png", "MLflow Model Registry: Version 2 Production, Version 1 Archived"),
                ],
                "explanation": (
                    "Build #1 finished successfully in 26 minutes: Kubeflow start 6 min, training pipeline 12 min, "
                    "rolling deployment 5.5 min. The Kubeflow run registered 'iris-classifier' version 2 (test "
                    "accuracy 0.9667) and promoted it to Production; version 1 was archived automatically. The "
                    "deployment created a new ReplicaSet (revision 3) whose 3 pods load models:/iris-classifier/"
                    "Production, i.e. version 2; the older ReplicaSets stay at 0 for rollback. The smoke test sent "
                    "33 predictions through the NGINX load balancer and all were answered correctly. This completes "
                    "the workflow of the assignment: Terraform creates Minikube, Jenkins automates the ML workflow, "
                    "MLflow manages the model versions, and Kubernetes serves the model behind the NGINX load balancer."
                ),
            },
        ],
    },
]