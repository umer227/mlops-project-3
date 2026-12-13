<#
  Build and start Jenkins in Docker, attached to the Minikube network so it can reach the cluster.

  - UI only on this computer: http://localhost:8090 (no setup wizard, no login: local demo only)
  - kubeconfig for the cluster is written OUTSIDE the repository (it contains the client key)
  - the project folder is mounted read-only at /project (Jenkinsfile + code)

  Usage: powershell -ExecutionPolicy Bypass -File scripts\jenkins.ps1 [-Rebuild]
#>
param([switch] $Rebuild, [string] $KubeDir = 'D:\DockerData\jenkins\kube')
$ErrorActionPreference = 'Stop'
$project = Split-Path $PSScriptRoot -Parent

if ($Rebuild -or -not (docker images -q mlops-jenkins:local)) {
    docker build -t mlops-jenkins:local (Join-Path $project 'jenkins')
    if ($LASTEXITCODE) { throw 'docker build failed' }
}

# kubeconfig with embedded certificates; API server address on the minikube Docker network
New-Item -ItemType Directory -Force $KubeDir | Out-Null
$ip = (minikube ip -p mlops).Trim()
$cfg = (kubectl config view --minify --flatten --context mlops) -join "`n"
$cfg = $cfg -replace 'server: https://127\.0\.0\.1:\d+', "server: https://${ip}:8443"
[IO.File]::WriteAllText((Join-Path $KubeDir 'config'), $cfg + "`n")

docker rm -f mlops-jenkins 2>$null | Out-Null
docker run -d --name mlops-jenkins --restart unless-stopped `
    --network mlops --memory 1200m `
    -p 127.0.0.1:8090:8080 `
    -v mlops_jenkins_home:/var/jenkins_home `
    -v "${KubeDir}:/var/jenkins_home/.kube:ro" `
    -v "${project}:/project:ro" `
    mlops-jenkins:local
if ($LASTEXITCODE) { throw 'docker run failed' }

Write-Host 'Waiting for Jenkins ...'
for ($i = 0; $i -lt 60; $i++) {
    try { if ((Invoke-WebRequest -UseBasicParsing http://localhost:8090/login -TimeoutSec 5).StatusCode -eq 200) { break } } catch { }
    Start-Sleep 5
}
docker exec mlops-jenkins kubectl get nodes
Write-Host 'Jenkins is up: http://localhost:8090/job/iris-mlops-cicd/'
