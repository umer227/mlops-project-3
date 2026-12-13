// CI/CD for the Iris MLOps stack (workflow: Terraform -> Minikube -> Jenkins -> MLflow -> Load balancer)
//
//   Validate  : Terraform fmt/validate, Kustomize render + server dry-run, Python syntax
//   Build     : compile the Kubeflow pipeline (KFP SDK -> YAML)
//   Train     : run preprocess -> train -> evaluate -> register on Kubeflow Pipelines;
//               the model is registered in MLflow and promoted Staging -> Production
//   Deploy    : roll the MLflow model server (3 replicas) so it loads the new Production model
//   Smoke test: predictions through the NGINX Ingress load balancer
//
// Jenkins runs in Docker on the Minikube network (scripts/jenkins.ps1). The project folder is
// mounted read-only at /project; with the code on GitHub, replace the Checkout stage by `checkout scm`.

// Kubeflow Pipelines parts needed to run a pipeline (UI/visualisation stay off to save memory)
def KFP_CORE = ['mysql', 'seaweedfs', 'workflow-controller', 'cache-server', 'metadata-grpc-deployment',
                'ml-pipeline', 'ml-pipeline-persistenceagent']

pipeline {
    agent any
    options {
        timeout(time: 150, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }
    parameters {
        booleanParam(name: 'RUN_TRAINING', defaultValue: true,
                     description: 'Run the Kubeflow pipeline (train, evaluate, register + promote in MLflow)')
    }
    environment {
        KUBECONFIG          = '/var/jenkins_home/.kube/config'
        PY                  = '/opt/venv/bin/python'
        TF_IN_AUTOMATION    = '1'
        TF_PLUGIN_CACHE_DIR = '/var/jenkins_home/.terraform.d/plugin-cache'
    }

    stages {
        stage('Checkout') {
            steps {
                deleteDir()
                sh '''
                    tar -C /project --exclude=./.git --exclude=./.venv --exclude=./infra/.terraform \
                        --exclude='*.tfstate*' --exclude=./infra/tfplan --exclude=./artifacts --exclude=./docs \
                        -cf - . | tar -xf -
                    ls -la
                '''
            }
        }

        stage('Validate') {
            steps {
                sh '''
                    mkdir -p "$TF_PLUGIN_CACHE_DIR"
                    terraform -chdir=infra fmt -check -recursive
                    terraform -chdir=infra init -backend=false -input=false -no-color
                    terraform -chdir=infra validate -no-color
                    kubectl kustomize k8s/serving > /dev/null && echo "k8s/serving renders"
                    kubectl kustomize k8s/mlflow  > /dev/null && echo "k8s/mlflow renders"
                    kubectl apply -k k8s/serving --dry-run=server
                    $PY -m py_compile pipeline/*.py scripts/*.py && echo "python syntax OK"
                '''
            }
        }

        stage('Compile pipeline') {
            steps {
                sh '$PY pipeline/iris_pipeline.py'
                archiveArtifacts artifacts: 'pipeline/iris_pipeline.yaml', fingerprint: true
            }
        }

        stage('Start Kubeflow') {
            when { expression { params.RUN_TRAINING } }
            steps {
                // 8 GB laptop: run the model server with 1 replica while Kubeflow trains
                sh 'kubectl scale deployment/iris-model -n model-serving --replicas=1'
                sh "kubectl scale deployment -n kubeflow ${KFP_CORE.join(' ')} --replicas=1"
                script {
                    for (d in KFP_CORE) {
                        sh "kubectl rollout status deployment/${d} -n kubeflow --timeout=900s"
                    }
                }
            }
        }

        stage('Train, evaluate & register (Kubeflow)') {
            when { expression { params.RUN_TRAINING } }
            steps {
                sh '''
                    kubectl port-forward -n kubeflow svc/ml-pipeline 8888:8888 > pf-kfp.log 2>&1 &
                    PF=$!; trap 'kill $PF' EXIT; sleep 5
                    $PY pipeline/run_pipeline.py --host http://localhost:8888 --register \
                        --version "jenkins-build-${BUILD_NUMBER}" --wait
                '''
            }
        }

        stage('Model registry (MLflow)') {
            steps {
                sh '''
                    kubectl port-forward -n mlflow svc/mlflow 5000:5000 > pf-mlflow.log 2>&1 &
                    PF=$!; trap 'kill $PF' EXIT; sleep 5
                    MLFLOW_TRACKING_URI=http://localhost:5000 $PY pipeline/show_registry.py
                '''
            }
        }

        stage('Stop Kubeflow') {
            when { expression { params.RUN_TRAINING } }
            steps {
                sh 'kubectl scale deployment --all -n kubeflow --replicas=0'
            }
        }

        stage('Deploy model (3 replicas)') {
            steps {
                sh '''
                    kubectl apply -k k8s/serving
                    kubectl rollout restart deployment/iris-model -n model-serving
                    kubectl rollout status deployment/iris-model -n model-serving --timeout=900s
                    kubectl get deployment,replicaset,pods -n model-serving -o wide
                '''
            }
        }

        stage('Smoke test via NGINX') {
            steps {
                sh '''
                    kubectl port-forward -n ingress-nginx svc/ingress-nginx-controller 8082:80 > pf-nginx.log 2>&1 &
                    PF=$!; trap 'kill $PF' EXIT; sleep 5
                    $PY scripts/smoke_test.py http://localhost:8082
                '''
            }
        }
    }

    post {
        failure {
            // leave the cluster usable: free Kubeflow memory, serving back to 3 replicas
            sh 'kubectl scale deployment --all -n kubeflow --replicas=0 || true'
            sh 'kubectl scale deployment/iris-model -n model-serving --replicas=3 || true'
        }
        success {
            echo 'Model trained, registered in MLflow (Production) and deployed behind NGINX.'
        }
    }
}
