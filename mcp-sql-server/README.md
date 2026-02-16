# MCP SQL Server for Azure SQL Database

This is a Model Context Protocol (MCP) server that provides SQL database tools for use with Azure AI Foundry models.

## Features

- **list_tables**: List all tables in the database
- **describe_table**: Get schema/structure of a specific table
- **run_query**: Execute SQL queries (SELECT, INSERT, UPDATE, DELETE)
- **get_sample_data**: Get sample rows from a table
- **get_table_relationships**: View foreign key relationships
- **search_tables**: Search for tables by name

## Local Development

### Prerequisites

1. Python 3.11+
2. ODBC Driver 18 for SQL Server ([Download](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server))

### Setup

```bash
# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
copy .env.example .env
# Edit .env with your SQL credentials
```

### Run Locally

```bash
python mcp_server.py
```

The server will start on `http://localhost:8080` with SSE transport.

## Deploy to Azure Container Apps

### Option 1: Using the deployment script

```powershell
# Edit the script first to set your resource group, ACR name, etc.
.\deploy-to-azure.ps1
```

### Option 2: Manual deployment

1. Build the Docker image:
   ```bash
   docker build -t mcp-sql-server .
   ```

2. Push to Azure Container Registry:
   ```bash
   az acr login --name youracrname
   docker tag mcp-sql-server youracrname.azurecr.io/mcp-sql-server:latest
   docker push youracrname.azurecr.io/mcp-sql-server:latest
   ```

3. Create Container App and deploy

## Authentication Options

### Option 1: SQL Authentication (username/password)
Set `SQL_USERNAME` and `SQL_PASSWORD` environment variables.

### Option 2: Managed Identity (Recommended for Azure)
1. Leave `SQL_USERNAME` and `SQL_PASSWORD` empty
2. Enable system-assigned managed identity on your Container App
3. Grant the identity access to your SQL database:
   ```sql
   CREATE USER [your-container-app-name] FROM EXTERNAL PROVIDER;
   ALTER ROLE db_datareader ADD MEMBER [your-container-app-name];
   ALTER ROLE db_datawriter ADD MEMBER [your-container-app-name];
   ```

## Using with Azure AI Foundry

1. Deploy the MCP server to Azure Container Apps
2. Get the URL (e.g., `https://mcp-sql-server.xxx.azurecontainerapps.io`)
3. In Azure AI Foundry:
   - Go to your project
   - Navigate to Tools > MCP Servers
   - Add new MCP server with the URL

## Security Considerations

- Use Managed Identity instead of SQL passwords in production
- Consider adding authentication to the MCP server endpoint
- Restrict network access using Container Apps networking
- Use Azure Key Vault for any secrets
