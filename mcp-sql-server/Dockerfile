# Use Python slim image based on Debian Bookworm
FROM python:3.11-slim-bookworm

# Install system dependencies for pyodbc and ODBC drivers
RUN apt-get update && apt-get install -y \
    curl \
    gnupg2 \
    unixodbc \
    unixodbc-dev \
    apt-transport-https \
    && rm -rf /var/lib/apt/lists/*

# Install Microsoft ODBC Driver 18 for SQL Server (Debian 12 Bookworm method)
RUN curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
    && curl https://packages.microsoft.com/config/debian/12/prod.list -o /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y msodbcsql18 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY mcp_server.py .

# Expose the port for the MCP server
EXPOSE 8080

# Set environment variables - Note: SQL_DRIVER is set without curly braces here
# The application will add them if needed
ENV SQL_SERVER=graph-api-sql-server.database.windows.net
ENV SQL_DATABASE=graph-api-database
ENV SQL_DRIVER="ODBC Driver 18 for SQL Server"

# Run the MCP server
CMD ["python", "mcp_server.py"]
