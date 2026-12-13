<#
  Step 4.7 - capture the output artifacts of a Kubeflow Pipelines run.
  * model file  : downloaded from the artifact store (SeaweedFS) via the KFP UI artifact proxy
  * metrics     : read from ML Metadata (MySQL) and written to metrics.json

  Requires: kubectl port-forward -n kubeflow svc/ml-pipeline-ui 8080:80
  Usage   : .\pipeline\fetch_artifacts.ps1 [-RunId <id>]   (default: latest run)
#>
param([string] $RunId)
$ErrorActionPreference = 'Stop'

function Invoke-Sql([string] $q) {
    kubectl exec -n kubeflow deploy/mysql -- mysql -uroot -N -B -e $q
}

if (-not $RunId) {
    $RunId = (Invoke-Sql "SELECT uri FROM metadb.Artifact ORDER BY id DESC LIMIT 1;") -replace '.*/iris-classification-pipeline/([^/]+)/.*', '$1'
}
Write-Host "Run: $RunId"
$rows = Invoke-Sql "SELECT a.id, t.name, a.uri FROM metadb.Artifact a JOIN metadb.Type t ON t.id=a.type_id WHERE a.uri LIKE '%/$RunId/%' ORDER BY a.id;"
$arts = $rows | ForEach-Object { $c = $_ -split "`t"; [pscustomobject]@{ Id = $c[0]; Type = $c[1]; Uri = $c[2]; Name = ($c[2] -split '/')[-1] } }

$dest = Join-Path (Split-Path $PSScriptRoot) "artifacts\$RunId"
New-Item -ItemType Directory -Force $dest | Out-Null

# --- model file -------------------------------------------------------------
$model = $arts | Where-Object Type -eq 'system.Model' | Select-Object -First 1
$key = $model.Uri -replace '^minio://mlpipeline/', ''
$url = 'http://localhost:8080/artifacts/get?source=minio&namespace=kubeflow&bucket=mlpipeline&key=' + [uri]::EscapeDataString($key)
Invoke-WebRequest -UseBasicParsing $url -OutFile (Join-Path $dest 'model.joblib')

# --- metrics ----------------------------------------------------------------
$metrics = [ordered]@{ run_id = $RunId }
foreach ($m in ($arts | Where-Object Type -eq 'system.Metrics')) {
    $props = Invoke-Sql "SELECT name, double_value FROM metadb.ArtifactProperty WHERE artifact_id=$($m.Id) AND double_value IS NOT NULL;"
    foreach ($p in $props) { $k, $v = $p -split "`t"; $metrics[$k] = [double]$v }
}
$metrics | ConvertTo-Json | Set-Content (Join-Path $dest 'metrics.json') -Encoding utf8

$arts | Select-Object Id, Type, Name | Format-Table -AutoSize | Out-Host
Get-ChildItem $dest | Select-Object Name, Length | Format-Table -AutoSize | Out-Host
Get-Content (Join-Path $dest 'metrics.json') | Out-Host
