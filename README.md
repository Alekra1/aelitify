
## Deployment

### Azure Container Apps

You can deploy this application to Azure Container Apps using the provided helper script.

**Prerequisites:**
1. [Azure CLI](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli) installed.
2. An active Azure subscription.

**Steps:**
1. Make sure you are logged in: `az login`
2. Run the deployment script:
   ```bash
   ./deploy.sh
   ```
   
This script will:
- Create a Resource Group `aelita-rg` in West Europe.
- Create an Azure Container Registry (ACR).
- Build and push the Docker image to ACR.
- Create and deploy to an Azure Container App environment.

Once complete, the script will output the URL of your deployed application.
