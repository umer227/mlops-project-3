# Captures every PowerShell screenshot for Phase 1-2 (Terraform + cluster).
$cap = Join-Path $PSScriptRoot 'capture.ps1'
$inf = 'D:\k8s-mlops-project\infra'

& $cap -Name fig01_tool_versions -Rows 22 -Commands 'terraform version', 'minikube version', 'kubectl version --client', 'docker --version'
& $cap -Name fig02_project_files -Rows 24 -Commands 'Get-ChildItem infra -Filter *.tf | Select-Object Name, Length, LastWriteTime'
& $cap -Name fig03_terraform_init -Cwd $inf -Rows 34 -Commands 'terraform init'
& $cap -Name fig04_terraform_validate -Cwd $inf -Rows 14 -Commands 'terraform fmt -check', 'terraform validate'
& $cap -Name fig05_terraform_plan -Cwd $inf -Rows 40 -Commands 'terraform show tfplan | Select-Object -Last 34'
& $cap -Name fig06_terraform_state -Cwd $inf -Rows 26 -Commands 'terraform state list', 'terraform output'
& $cap -Name fig07_cluster_status -Rows 22 -Commands 'minikube status -p mlops', 'kubectl get nodes -o wide'
& $cap -Name fig08_namespaces_storage -Rows 30 -Commands 'kubectl get namespaces', 'kubectl get pvc -n mlflow', 'kubectl get pods -n ingress-nginx'
