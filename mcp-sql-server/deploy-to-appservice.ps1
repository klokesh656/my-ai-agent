# Deploy MCP SQL Server to Azure App Service (Web App for Containers)
# This is an alternative to Container Apps that requires fewer permissions

# Configuration - UPDATE THESE VALUES
$RESOURCE_GROUP = "DefaultResourceGroup-EUS"
$LOCATION = "eastus"
$APP_SERVICE_PLAN = "mcp-sql-plan"
$WEB_APP_NAME = "mcp-sql-server-app"  # Must be globally unique
$ACR_NAME = "vcisodbacr"  # Your existing ACR

# SQL Server credentials
$SQL_SERVER = "graph-api-sql-server.database.windows.net"
$SQL_DATABASE = "graph-api-database"
$SQL_USERNAME = ""  # Leave empty for Managed Identity
$SQL_PASSWORD = ""

Write-Host "=== Step 1: Rebuild Docker Image (with fixed Dockerfile) ===" -ForegroundColor Cyan
az acr build --registry $ACR_NAME --image mcp-sql-server:latest .

if ($LASTEXITCODE -ne 0) {
    Write-Host "Docker build failed. Please check the Dockerfile." -ForegroundColor Red
    exit 1
}

Write-Host "=== Step 2: Create App Service Plan ===" -ForegroundColor Cyan
az appservice plan create `
    --name $APP_SERVICE_PLAN `
    --resource-group $RESOURCE_GROUP `
    --location $LOCATION `
    --is-linux `
    --sku B1

Write-Host "=== Step 3: Get ACR Credentials ===" -ForegroundColor Cyan
$ACR_LOGIN_SERVER = az acr show --name $ACR_NAME --query loginServer -o tsv
$ACR_PASSWORD = az acr credential show --name $ACR_NAME --query "passwords[0].value" -o tsv

Write-Host "=== Step 4: Create Web App ===" -ForegroundColor Cyan
az webapp create `
    --name $WEB_APP_NAME `
    --resource-group $RESOURCE_GROUP `
    --plan $APP_SERVICE_PLAN `
    --deployment-container-image-name "$ACR_LOGIN_SERVER/mcp-sql-server:latest"

Write-Host "=== Step 5: Configure Container Registry ===" -ForegroundColor Cyan
az webapp config container set `
    --name $WEB_APP_NAME `
    --resource-group $RESOURCE_GROUP `
    --container-image-name "$ACR_LOGIN_SERVER/mcp-sql-server:latest" `
    --container-registry-url "https://$ACR_LOGIN_SERVER" `
    --container-registry-user $ACR_NAME `
    --container-registry-password $ACR_PASSWORD

Write-Host "=== Step 6: Configure Environment Variables ===" -ForegroundColor Cyan
az webapp config appsettings set `
    --name $WEB_APP_NAME `
    --resource-group $RESOURCE_GROUP `
    --settings `
        SQL_SERVER=$SQL_SERVER `
        SQL_DATABASE=$SQL_DATABASE `
        SQL_USERNAME=$SQL_USERNAME `
        SQL_PASSWORD=$SQL_PASSWORD `
        WEBSITES_PORT=8080

Write-Host "=== Step 7: Enable Managed Identity ===" -ForegroundColor Cyan
az webapp identity assign `
    --name $WEB_APP_NAME `
    --resource-group $RESOURCE_GROUP

Write-Host "=== Step 8: Get the MCP Server URL ===" -ForegroundColor Cyan
$MCP_URL = az webapp show `
    --name $WEB_APP_NAME `
    --resource-group $RESOURCE_GROUP `
    --query "defaultHostName" -o tsv

Write-Host ""
Write-Host "=============================================" -ForegroundColor Green
Write-Host "MCP Server deployed successfully!" -ForegroundColor Green
Write-Host "=============================================" -ForegroundColor Green
Write-Host ""
Write-Host "MCP Server URL: https://$MCP_URL" -ForegroundColor Yellow
Write-Host ""
Write-Host "Use this URL in Azure AI Foundry to connect to your MCP server." -ForegroundColor Cyan
Write-Host ""
Write-Host "IMPORTANT: Grant the Web App's Managed Identity access to your SQL database:" -ForegroundColor Magenta
Write-Host "1. Go to Azure Portal > SQL Database > graph-api-database" -ForegroundColor White
Write-Host "2. Go to Settings > Microsoft Entra ID (Active Directory)" -ForegroundColor White  
Write-Host "3. Connect to your SQL database and run:" -ForegroundColor White
Write-Host "   CREATE USER [$WEB_APP_NAME] FROM EXTERNAL PROVIDER;" -ForegroundColor Gray
Write-Host "   ALTER ROLE db_datareader ADD MEMBER [$WEB_APP_NAME];" -ForegroundColor Gray
Write-Host "   ALTER ROLE db_datawriter ADD MEMBER [$WEB_APP_NAME];" -ForegroundColor Gray
