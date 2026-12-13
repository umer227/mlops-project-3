# Input variables - sized for a laptop with 8 GB RAM / 4 cores.

variable "cluster_name" {
  description = "Name of the minikube cluster/profile"
  type        = string
  default     = "mlops"
}

variable "kubernetes_version" {
  description = "Kubernetes version for the cluster"
  type        = string
  default     = "v1.34.0"
}

variable "nodes" {
  description = "Number of nodes (1 fits an 8 GB laptop; multi-node needs more RAM)"
  type        = number
  default     = 1
}

variable "driver" {
  description = "minikube driver (docker = runs the node inside Docker Desktop)"
  type        = string
  default     = "docker"
}

variable "cpus" {
  description = "CPUs given to the minikube node"
  type        = number
  default     = 4
}

variable "memory" {
  description = "Memory given to the minikube node"
  type        = string
  default     = "4500mb"
}

variable "disk_size" {
  description = "Disk size of the minikube node"
  type        = string
  default     = "30000mb"
}

variable "addons" {
  description = "minikube addons to enable (ingress = NGINX Ingress controller)"
  type        = list(string)
  default     = ["default-storageclass", "storage-provisioner", "ingress", "metrics-server"]
}

variable "namespaces" {
  description = "Namespaces for each part of the MLOps stack"
  type        = list(string)
  default     = ["mlflow", "model-serving", "jenkins"]
}

variable "mlflow_storage_size" {
  description = "Persistent volume size for MLflow (tracking DB + model artifacts)"
  type        = string
  default     = "5Gi"
}
