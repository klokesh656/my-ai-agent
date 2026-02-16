# Deploy MCP SQL Server to Azure Container Apps
# Run this script from the mcp-sql-server directory

# Configuration - UPDATE THESE VALUES
$RESOURCE_GROUP = "your-resource-group"
$LOCATION = "eastus"
$CONTAINER_APP_ENV = "mcp-sql-env"
$CONTAINER_APP_NAME = "mcp-sql-server"
$ACR_NAME = "your-acr-name"  # Azure Container Registry name (must be globally unique)

# SQL Server credentials (use Azure Key Vault in production)
$SQL_SERVER = "your-sql-server.database.windows.net"
$SQL_DATABASE = "your-database-name"
# Leave empty to use Managed Identity
$SQL_USERNAME = ""
$SQL_PASSWORD = ""

Write-Host "=== Step 1: Login to Azure ===" -ForegroundColor Cyan
az login

Write-Host "=== Step 2: Create Resource Group (if not exists) ===" -ForegroundColor Cyan
az group create --name $RESOURCE_GROUP --location $LOCATION

Write-Host "=== Step 3: Create Azure Container Registry ===" -ForegroundColor Cyan
az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic --admin-enabled true

Write-Host "=== Step 4: Build and Push Docker Image ===" -ForegroundColor Cyan
az acr build --registry $ACR_NAME --image mcp-sql-server:latest .

Write-Host "=== Step 5: Create Container Apps Environment ===" -ForegroundColor Cyan
az containerapp env create `
    --name $CONTAINER_APP_ENV `
    --resource-group $RESOURCE_GROUP `
    --location $LOCATION

Write-Host "=== Step 6: Get ACR Credentials ===" -ForegroundColor Cyan
$ACR_LOGIN_SERVER = az acr show --name $ACR_NAME --query loginServer -o tsv
$ACR_PASSWORD = az acr credential show --name $ACR_NAME --query "passwords[0].value" -o tsv

Write-Host "=== Step 7: Deploy Container App ===" -ForegroundColor Cyan
az containerapp create `
    --name $CONTAINER_APP_NAME `
    --resource-group $RESOURCE_GROUP `
    --environment $CONTAINER_APP_ENV `
    --image "$ACR_LOGIN_SERVER/mcp-sql-server:latest" `
    --target-port 8080 `
    --ingress external `
    --registry-server $ACR_LOGIN_SERVER `
    --registry-username $ACR_NAME `
    --registry-password $ACR_PASSWORD `
    --env-vars `
        "SQL_SERVER=$SQL_SERVER" `
        "SQL_DATABASE=$SQL_DATABASE" `
        "SQL_USERNAME=$SQL_USERNAME" `
        "SQL_PASSWORD=$SQL_PASSWORD" `
    --min-replicas 1 `
    --max-replicas 3 `
    --cpu 0.5 `
    --memory 1.0Gi

Write-Host "=== Step 8: Enable Managed Identity ===" -ForegroundColor Cyan
az containerapp identity assign `
    --name $CONTAINER_APP_NAME `
    --resource-group $RESOURCE_GROUP `
    --system-assigned

Write-Host "=== Step 9: Get the MCP Server URL ===" -ForegroundColor Cyan
$MCP_URL = az containerapp show `
    --name $CONTAINER_APP_NAME `
    --resource-group $RESOURCE_GROUP `
    --query "properties.configuration.ingress.fqdn" -o tsv

Write-Host ""
Write-Host "=============================================" -ForegroundColor Green
Write-Host "MCP Server deployed successfully!" -ForegroundColor Green
Write-Host "=============================================" -ForegroundColor Green
Write-Host ""
Write-Host "MCP Server URL: https://$MCP_URL" -ForegroundColor Yellow
Write-Host ""
Write-Host "Use this URL in Azure AI Foundry to connect to your MCP server." -ForegroundColor Cyan
Write-Host ""
Write-Host "IMPORTANT: Grant the Container App's Managed Identity access to your SQL database:" -ForegroundColor Magenta
Write-Host "1. Go to Azure Portal > SQL Database > graph-api-database" -ForegroundColor White
Write-Host "2. Go to Settings > Microsoft Entra ID (Active Directory)" -ForegroundColor White
Write-Host "3. Add the Container App's managed identity as a user" -ForegroundColor White
Write-Host "4. Run this SQL to grant permissions:" -ForegroundColor White
Write-Host "   CREATE USER [$CONTAINER_APP_NAME] FROM EXTERNAL PROVIDER;" -ForegroundColor Gray
Write-Host "   ALTER ROLE db_datareader ADD MEMBER [$CONTAINER_APP_NAME];" -ForegroundColor Gray
Write-Host "   ALTER ROLE db_datawriter ADD MEMBER [$CONTAINER_APP_NAME];" -ForegroundColor Gray
