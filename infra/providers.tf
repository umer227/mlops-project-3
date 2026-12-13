# Step 2.1 - Provider configuration
#
# minikube provider   : creates the local Kubernetes cluster (control plane + node)
# kubernetes provider : creates in-cluster resources (namespaces, storage) on that cluster

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    minikube = {
      source  = "scott-the-programmer/minikube"
      version = "~> 0.8"
    }
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 3.6"
    }
  }
}

provider "minikube" {
  kubernetes_version = var.kubernetes_version
}

# Connect the Kubernetes provider to the cluster Terraform just created.
provider "kubernetes" {
  host                   = minikube_cluster.mlops.host
  client_certificate     = minikube_cluster.mlops.client_certificate
  client_key             = minikube_cluster.mlops.client_key
  cluster_ca_certificate = minikube_cluster.mlops.cluster_ca_certificate
}
