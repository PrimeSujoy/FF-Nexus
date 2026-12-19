# Deployment Guide: Microsoft Azure (Azure Container Apps)

## Prerequisites
- Azure account (`https://portal.azure.com`) and Azure CLI (`az`).

## Step-by-Step Instructions
1. Create a resource group and Container Apps environment:
   ```bash
   az group create --name ff-nexus-rg --location southeastasia
   az containerapp env create --name ff-nexus-env --resource-group ff-nexus-rg --location southeastasia
   ```
2. Build and deploy from `Dockerfile` (push to ACR or GitHub Container Registry):
   ```bash
   az containerapp up --name ff-nexus --resource-group ff-nexus-rg \
     --environment ff-nexus-env --source . --ingress external --target-port 8501
   ```
3. Configure secrets (`JWT_SECRET`, `VAULT_ENCRYPTION_KEY`, `BOOTSTRAP_ADMIN_PASSWORD`, Azure PostgreSQL `DATABASE_URL`) in Container App Secrets & Environment Variables.

## Platform Specs & Limits (Verified)
- **Consumption Free Grant**: 180,000 vCPU-seconds, 360,000 GiB-seconds, and 2 million requests per month.
- **WebSockets**: Natively supported on external ingress. Use `--min-replicas 1` to eliminate cold starts (consumes active grant).

## Official Documentation
- https://learn.microsoft.com/azure/container-apps/
