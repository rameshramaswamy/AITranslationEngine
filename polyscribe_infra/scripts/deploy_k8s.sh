#!/bin/bash
set -e

# Configuration
CLUSTER_NAME="polyscribe-cluster"
IMAGE_NAME="polyscribe:latest"

echo "--- PolyScribe K8s Deployer ---"

# 1. Check for Secrets
if [ ! -f .env ]; then
    echo "Error: .env file missing. Please create one with API Keys."
    exit 1
fi

# 2. Create Kubernetes Secret from .env
# Note: In prod, do not do this. Use SealedSecrets.
echo "Generatig Secret Manifest..."
kubectl create secret generic polyscribe-secrets \
    --from-env-file=.env \
    --dry-run=client -o yaml > polyscribe_infra/k8s/base/secret-generated.yaml

# Add secret to kustomize dynamically
cd polyscribe_infra/k8s/base
kustomize edit add resource secret-generated.yaml
cd ../../..

# 3. Build Docker Image
echo "Building Docker Image..."
docker build -t $IMAGE_NAME -f polyscribe_infra/docker/Dockerfile .

# 4. Load Image (If using Kind/Minikube)
if command -v kind &> /dev/null; then
    echo "Loading image into KIND cluster..."
    kind load docker-image $IMAGE_NAME --name $CLUSTER_NAME
elif command -v minikube &> /dev/null; then
    echo "Loading image into Minikube..."
    minikube image load $IMAGE_NAME
fi

# 5. Apply Infrastructure (Redis/Postgres/MinIO)
# Assuming a separate infra file or helm charts. 
# For this demo, we assume they are running or use the docker-compose logic mapped to k8s.

# 6. Apply App
echo "Applying Manifests..."
kubectl apply -k polyscribe_infra/k8s/base

echo "--- Deployment Triggered ---"
echo "Monitor: kubectl get pods"