# Step 2.2 / 2.3 - Infrastructure resources
#
# Local setup, so there is no cloud VPC: minikube creates its own Docker network.

# --- Kubernetes cluster (control plane + node) -----------------------------
resource "minikube_cluster" "mlops" {
  cluster_name = var.cluster_name
  driver       = var.driver
  nodes        = var.nodes
  cpus         = var.cpus
  memory       = var.memory
  disk_size    = var.disk_size
  addons       = var.addons
}

# --- Namespaces for each component -----------------------------------------
resource "kubernetes_namespace_v1" "stack" {
  for_each = toset(var.namespaces)

  metadata {
    name = each.value
    labels = {
      "app.kubernetes.io/part-of"    = "k8s-mlops"
      "app.kubernetes.io/managed-by" = "terraform"
    }
  }
}

# --- Storage: persistent volume for MLflow ----------------------------------
resource "kubernetes_persistent_volume_claim_v1" "mlflow" {
  metadata {
    name      = "mlflow-data"
    namespace = kubernetes_namespace_v1.stack["mlflow"].metadata[0].name
  }

  spec {
    access_modes       = ["ReadWriteOnce"]
    storage_class_name = "standard"
    resources {
      requests = {
        storage = var.mlflow_storage_size
      }
    }
  }

  wait_until_bound = false
}
