#!/bin/bash
set -e

# Configuration
APP_NAME="aelita-morph"
RESOURCE_GROUP="aelita-rg-swit" # New RG for North Europe to avoid conflict
LOCATION="switzerlandnorth" # Switched to North Europe due to policy in West Europe
# ACR_NAME will be determined dynamically to allow reuse

# Colors for output
GREEN='\033[0;32m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting deployment for $APP_NAME...${NC}"

# Check for az CLI
if ! command -v az &> /dev/null; then
    echo "Azure CLI could not be found. Please install it first."
    exit 1
fi

# Check if logged in
echo "Checking Azure login status..."
az account show > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "Please login to Azure:"
    az login
fi

# Register required providers (common issue with Student subscriptions)
echo -e "${GREEN}Ensuring required Resource Providers are registered...${NC}"
for provider in Microsoft.ContainerRegistry Microsoft.App Microsoft.OperationalInsights; do
    state=$(az provider show --namespace $provider --query "registrationState" -o tsv)
    if [ "$state" != "Registered" ]; then
        echo "Registering $provider..."
        az provider register --namespace $provider
        
        # Wait for registration
        echo "Waiting for $provider to register (this may take a few minutes)..."
        while [ "$(az provider show --namespace $provider --query "registrationState" -o tsv)" != "Registered" ]; do
            sleep 10
            echo -n "."
        done
        echo -e "\n$provider registered."
    else
        echo "$provider is already registered."
    fi
done

# Create Resource Group
echo -e "${GREEN}Creating Resource Group '$RESOURCE_GROUP' in '$LOCATION'...${NC}"
az group create --name $RESOURCE_GROUP --location $LOCATION

# Create Azure Container Registry
# Create Azure Container Registry
# Check if ACR exists in the RG first to reuse it.
# We prioritize 'aelitaregistry23056' as we know it has the image, or find one with the repo.
EXISTING_ACR=""
KNOWN_GOOD_ACR="aelitaregistry23056"
if az acr show --name $KNOWN_GOOD_ACR --resource-group $RESOURCE_GROUP >/dev/null 2>&1; then
    EXISTING_ACR=$KNOWN_GOOD_ACR
else
    # Fallback to finding any
    EXISTING_ACR=$(az acr list --resource-group $RESOURCE_GROUP --query "[0].name" -o tsv 2>/dev/null || true)
fi

if [ -n "$EXISTING_ACR" ]; then
    ACR_NAME=$EXISTING_ACR
    echo -e "${GREEN}Using existing ACR: $ACR_NAME${NC}"
else
    ACR_NAME="aelitaregistry${RANDOM}"
    echo -e "${GREEN}Creating Azure Container Registry in $LOCATION (this might take a moment)...${NC}"
    # Explicitly specifying location allows creating ACR in a different region than the RG if needed
    az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic --admin-enabled true --location $LOCATION
fi

echo -e "${GREEN}Logging into ACR...${NC}"
az acr login --name $ACR_NAME

# Build and Push Image
IMAGE_TAG="$ACR_NAME.azurecr.io/$APP_NAME:latest"

if [ "$1" == "--skip-build" ]; then
    echo -e "${GREEN}Skipping Docker build and push as requested...${NC}"
else
    echo -e "${GREEN}Building Docker image locally...${NC}"
    # Use local docker build since ACR Tasks (cloud build) is restricted for Student subscriptions
    # Using --no-cache because user reported stale frontend code persisting
    docker build --no-cache -t $IMAGE_TAG .

    echo -e "${GREEN}Pushing image to ACR (this depends on your upload speed)...${NC}"
    docker push $IMAGE_TAG
fi

# Create Container App Environment (required for Container Apps)
ENV_NAME="$APP_NAME-env"
echo -e "${GREEN}Creating Container App Environment '$ENV_NAME'...${NC}"
az containerapp env create \
    --name $ENV_NAME \
    --resource-group $RESOURCE_GROUP \
    --location $LOCATION

# Deploy to Container App
echo -e "${GREEN}Deploying to Azure Container App...${NC}"

# Check if app already exists
if az containerapp show --name $APP_NAME --resource-group $RESOURCE_GROUP >/dev/null 2>&1; then
    echo -e "${GREEN}Updating existing Container App...${NC}"
    # Update existing app with new image
    az containerapp update \
        --name $APP_NAME \
        --resource-group $RESOURCE_GROUP \
        --image "$ACR_NAME.azurecr.io/$APP_NAME:latest" \
        --cpu 4.0 \
        --memory 8.0Gi \
        --min-replicas 1 \
        --max-replicas 1 \
        --set-env-vars "OMP_NUM_THREADS=1" "OPENBLAS_NUM_THREADS=1" "MKL_NUM_THREADS=1" "VECLIB_MAXIMUM_THREADS=1" "NUMEXPR_NUM_THREADS=1" "CV_THREAD_COUNT=1" "RENDER_WIDTH=640" "NUM_PARTICLES=35000" "JPEG_QUALITY=80" "FRAME_BATCH=20" \
        --query properties.configuration.ingress.fqdn
else
    echo -e "${GREEN}Creating new Container App...${NC}"
    az containerapp create \
        --name $APP_NAME \
        --resource-group $RESOURCE_GROUP \
        --environment $ENV_NAME \
        --image "$ACR_NAME.azurecr.io/$APP_NAME:latest" \
        --cpu 4.0 \
        --memory 8.0Gi \
        --target-port 8080 \
        --ingress 'external' \
        --registry-server "$ACR_NAME.azurecr.io" \
        --min-replicas 1 \
        --max-replicas 1 \
        --env-vars "OMP_NUM_THREADS=1" "OPENBLAS_NUM_THREADS=1" "MKL_NUM_THREADS=1" "VECLIB_MAXIMUM_THREADS=1" "NUMEXPR_NUM_THREADS=1" "CV_THREAD_COUNT=1" "RENDER_WIDTH=640" "NUM_PARTICLES=35000" "JPEG_QUALITY=80" "FRAME_BATCH=20" \
        --query properties.configuration.ingress.fqdn
fi

echo -e "${GREEN}Deployment Complete!${NC}"
