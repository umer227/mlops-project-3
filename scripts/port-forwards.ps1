<#
  Keeps the local tunnels to the cluster UIs open (restarts them if they drop):
    http://localhost:8080  Kubeflow Pipelines UI + API
    http://localhost:5000  MLflow tracking server / Model Registry
    http://localhost:8081  NGINX Ingress (model load balancer)
  Stop with Ctrl-C.
#>
$forwards = @(
    @{ Name = 'kubeflow';      Args = @('port-forward', '-n', 'kubeflow',      'svc/ml-pipeline-ui',          '8080:80')   },
    @{ Name = 'mlflow';        Args = @('port-forward', '-n', 'mlflow',        'svc/mlflow',                  '5000:5000') },
    @{ Name = 'ingress-nginx'; Args = @('port-forward', '-n', 'ingress-nginx', 'svc/ingress-nginx-controller', '8081:80')   }
)
$procs = @{}
try {
    while ($true) {
        foreach ($f in $forwards) {
            $p = $procs[$f.Name]
            if (-not $p -or $p.HasExited) {
                if ($p) { Write-Host "$(Get-Date -f HH:mm:ss) $($f.Name) tunnel dropped - restarting" }
                $procs[$f.Name] = Start-Process kubectl -ArgumentList $f.Args -NoNewWindow -PassThru
                Write-Host "$(Get-Date -f HH:mm:ss) $($f.Name): kubectl $($f.Args -join ' ')"
            }
        }
        Start-Sleep -Seconds 3
    }
}
finally {
    $procs.Values | Where-Object { $_ -and -not $_.HasExited } | Stop-Process -Force
}
