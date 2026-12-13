output "cluster_name" {
  description = "minikube profile name (use: minikube -p <name> ...)"
  value       = minikube_cluster.mlops.cluster_name
}

output "cluster_host" {
  description = "Kubernetes API server endpoint"
  value       = minikube_cluster.mlops.host
}

output "namespaces" {
  description = "Namespaces created for the MLOps stack"
  value       = [for ns in kubernetes_namespace_v1.stack : ns.metadata[0].name]
}
