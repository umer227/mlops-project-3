<#
  Step 7.9 - send predictions through the NGINX Ingress load balancer and show which
  model pod served each request (from the NGINX access log: $upstream_addr).

  Needs: kubectl port-forward -n ingress-nginx svc/ingress-nginx-controller 8081:80
         (scripts/port-forwards.ps1 starts it)
  Usage: powershell -ExecutionPolicy Bypass -File scripts\test_load_balancing.ps1 [-Requests 30]
#>
param([int] $Requests = 30, [string] $Url = 'http://localhost:8081/invocations')
$ErrorActionPreference = 'Stop'

$classes = @('setosa', 'versicolor', 'virginica')
$samples = @(
    @(5.1, 3.5, 1.4, 0.2),   # setosa
    @(6.0, 2.7, 5.1, 1.6),   # versicolor
    @(6.9, 3.1, 5.4, 2.1)    # virginica
)

# --- 1. one batch request, show the predictions ---------------------------------
$body = @{ dataframe_split = @{
        columns = @('sepal_length', 'sepal_width', 'petal_length', 'petal_width')
        data    = $samples } } | ConvertTo-Json -Depth 5 -Compress
$r = Invoke-RestMethod -Method Post -Uri $Url -ContentType 'application/json' -Body $body
Write-Host "Prediction request through NGINX: $Url"
for ($i = 0; $i -lt $samples.Count; $i++) {
    $p = [int]$r.predictions[$i]
    Write-Host ("  {0,-22} -> class {1} ({2})" -f ($samples[$i] -join ', '), $p, $classes[$p])
}

# --- 2. many requests --------------------------------------------------------------
$since = (Get-Date).ToUniversalTime().AddSeconds(-2).ToString('yyyy-MM-ddTHH:mm:ssZ')
$ok = 0
for ($n = 1; $n -le $Requests; $n++) {
    $s = $samples[$n % 3]
    $b = @{ dataframe_split = @{ columns = @('sepal_length', 'sepal_width', 'petal_length', 'petal_width'); data = @(, $s) } } | ConvertTo-Json -Depth 5 -Compress
    $null = Invoke-RestMethod -Method Post -Uri $Url -ContentType 'application/json' -Body $b
    $ok++
}
Write-Host "`nSent $ok/$Requests prediction requests through NGINX"

# --- 3. which pod answered? (NGINX access log -> upstream address) ---------------
Start-Sleep -Seconds 2
$pods = @{}
kubectl get pods -n model-serving -l app=iris-model --no-headers -o custom-columns=IP:.status.podIP,NAME:.metadata.name |
    ForEach-Object { $ip, $name = $_ -split '\s+'; if ($ip) { $pods[$ip] = $name } }
$lines = kubectl logs -n ingress-nginx deploy/ingress-nginx-controller --since-time=$since |
    Where-Object { $_ -match 'POST /invocations' -and $_ -match 'model-serving-iris-model' }
$hits = $lines | ForEach-Object { if ($_ -match '\]\s+\[[^\]]*\]\s+(\d+\.\d+\.\d+\.\d+):\d+') { $matches[1] } }
Write-Host "Requests per model pod (from NGINX access log, $($hits.Count) requests incl. the batch request):"
$hits | Group-Object | Sort-Object Name | ForEach-Object {
    '  {0,-30} {1,-14} {2,3} requests  {3}' -f $pods[$_.Name], $_.Name, $_.Count, ('#' * $_.Count)
} | Write-Host
