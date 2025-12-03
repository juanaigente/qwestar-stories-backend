#!/bin/bash

echo "Building the project..."

gcloud auth configure-docker us-east4-docker.pkg.dev

docker buildx build --platform=linux/amd64 --no-cache --provenance=false -t qwestar-ai-backend -f .docker/Dockerfile .

docker tag qwestar-ai-backend us-east4-docker.pkg.dev/qwestar-ai/back-qwestar-ai/backend-dev:latest

docker --debug push us-east4-docker.pkg.dev/qwestar-ai/back-qwestar-ai/backend-dev:latest

echo "Docker image pushed successfully. Exiting..."