"""
MCP Server for Azure SQL Database - Graph API Database
This server exposes SQL query capabilities via the Model Context Protocol.
"""

import os
import json
import pyodbc
from typing import Any
from mcp.server.fastmcp import FastMCP
from mcp.server.sse import SseServerTransport
from mcp.server.transport_security import TransportSecuritySettings

# Initialize MCP server
mcp = FastMCP(
    "Azure SQL MCP Server",
    host="0.0.0.0",
    port=8080,
)

# Database connection settings from environment variables
SQL_SERVER = os.getenv("SQL_SERVER", "your-sql-server.database.windows.net")
SQL_DATABASE = os.getenv("SQL_DATABASE", "your-database-name")
SQL_USERNAME = os.getenv("SQL_USERNAME", "")
SQL_PASSWORD = os.getenv("SQL_PASSWORD", "")
# Handle driver name with or without curly braces
_driver = os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server")
SQL_DRIVER = _driver if _driver.startswith("{") else "{" + _driver + "}"


def get_connection_string() -> str:
    """Build the connection string for Azure SQL."""
    # Check if using Azure AD authentication (no username/password)
    if not SQL_USERNAME or not SQL_PASSWORD:
        # Use Azure AD Default credential (Managed Identity in Azure)
        return (
            f"Driver={SQL_DRIVER};"
            f"Server=tcp:{SQL_SERVER},1433;"
            f"Database={SQL_DATABASE};"
            f"Encrypt=yes;"
            f"TrustServerCertificate=no;"
            f"Connection Timeout=30;"
            f"Authentication=ActiveDirectoryDefault;"
        )
    else:
        # Use SQL authentication
        return (
            f"Driver={SQL_DRIVER};"
            f"Server=tcp:{SQL_SERVER},1433;"
            f"Database={SQL_DATABASE};"
            f"Uid={SQL_USERNAME};"
            f"Pwd={SQL_PASSWORD};"
            f"Encrypt=yes;"
            f"TrustServerCertificate=no;"
            f"Connection Timeout=30;"
        )


def execute_query(query: str) -> dict[str, Any]:
    """Execute a SQL query and return results."""
    try:
        conn_str = get_connection_string()
        with pyodbc.connect(conn_str) as conn:
            cursor = conn.cursor()
            cursor.execute(query)
            
            # Check if query returns results
            if cursor.description:
                columns = [column[0] for column in cursor.description]
                rows = cursor.fetchall()
                results = [dict(zip(columns, row)) for row in rows]
                return {
                    "success": True,
                    "row_count": len(results),
                    "columns": columns,
                    "data": results
                }
            else:
                # For INSERT, UPDATE, DELETE
                conn.commit()
                return {
                    "success": True,
                    "message": f"Query executed successfully. Rows affected: {cursor.rowcount}"
                }
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


@mcp.tool()
def list_tables() -> str:
    """List all tables in the database."""
    query = """
    SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE
    FROM INFORMATION_SCHEMA.TABLES
    ORDER BY TABLE_SCHEMA, TABLE_NAME
    """
    result = execute_query(query)
    return json.dumps(result, indent=2, default=str)


@mcp.tool()
def describe_table(table_name: str, schema: str = "dbo") -> str:
    """
    Get the schema/structure of a specific table.
    
    Args:
        table_name: Name of the table to describe
        schema: Schema name (default: dbo)
    """
    query = f"""
    SELECT 
        COLUMN_NAME,
        DATA_TYPE,
        CHARACTER_MAXIMUM_LENGTH,
        IS_NULLABLE,
        COLUMN_DEFAULT
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_NAME = '{table_name}' AND TABLE_SCHEMA = '{schema}'
    ORDER BY ORDINAL_POSITION
    """
    result = execute_query(query)
    return json.dumps(result, indent=2, default=str)


@mcp.tool()
def run_query(query: str) -> str:
    """
    Execute a SQL query against the database.
    
    Args:
        query: The SQL query to execute. Supports SELECT, INSERT, UPDATE, DELETE.
    """
    # Basic safety check - you may want to add more restrictions
    result = execute_query(query)
    return json.dumps(result, indent=2, default=str)


@mcp.tool()
def get_sample_data(table_name: str, schema: str = "dbo", limit: int = 10) -> str:
    """
    Get sample data from a table.
    
    Args:
        table_name: Name of the table
        schema: Schema name (default: dbo)
        limit: Number of rows to return (default: 10)
    """
    query = f"SELECT TOP {limit} * FROM [{schema}].[{table_name}]"
    result = execute_query(query)
    return json.dumps(result, indent=2, default=str)


@mcp.tool()
def get_table_relationships(table_name: str = None) -> str:
    """
    Get foreign key relationships for tables.
    
    Args:
        table_name: Optional table name to filter relationships
    """
    where_clause = f"AND tp.name = '{table_name}'" if table_name else ""
    query = f"""
    SELECT 
        tp.name AS parent_table,
        cp.name AS parent_column,
        tr.name AS referenced_table,
        cr.name AS referenced_column,
        fk.name AS constraint_name
    FROM sys.foreign_keys fk
    INNER JOIN sys.tables tp ON fk.parent_object_id = tp.object_id
    INNER JOIN sys.tables tr ON fk.referenced_object_id = tr.object_id
    INNER JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
    INNER JOIN sys.columns cp ON fkc.parent_object_id = cp.object_id AND fkc.parent_column_id = cp.column_id
    INNER JOIN sys.columns cr ON fkc.referenced_object_id = cr.object_id AND fkc.referenced_column_id = cr.column_id
    WHERE 1=1 {where_clause}
    ORDER BY tp.name, cp.name
    """
    result = execute_query(query)
    return json.dumps(result, indent=2, default=str)


@mcp.tool()
def search_tables(search_term: str) -> str:
    """
    Search for tables containing a specific term in their name.
    
    Args:
        search_term: Term to search for in table names
    """
    query = f"""
    SELECT TABLE_SCHEMA, TABLE_NAME, TABLE_TYPE
    FROM INFORMATION_SCHEMA.TABLES
    WHERE TABLE_NAME LIKE '%{search_term}%'
    ORDER BY TABLE_SCHEMA, TABLE_NAME
    """
    result = execute_query(query)
    return json.dumps(result, indent=2, default=str)


if __name__ == "__main__":
    import uvicorn
    from starlette.applications import Starlette
    from starlette.routing import Route, Mount
    from starlette.responses import Response, JSONResponse
    
    # Create SSE transport with DNS rebinding protection disabled for Azure Container Apps
    # This is necessary because Azure Container Apps acts as a reverse proxy
    security_settings = TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    )
    sse = SseServerTransport("/messages/", security_settings=security_settings)
    
    async def handle_sse(request):
        """Handle SSE connections."""
        async with sse.connect_sse(
            request.scope, request.receive, request._send
        ) as streams:
            await mcp._mcp_server.run(
                streams[0], 
                streams[1], 
                mcp._mcp_server.create_initialization_options()
            )
        return Response()
    
    async def health_check(request):
        """Health check endpoint."""
        return JSONResponse({"status": "healthy", "service": "Azure SQL MCP Server"})
    
    # Create Starlette app with routes
    app = Starlette(
        routes=[
            Route("/health", health_check),
            Route("/sse", handle_sse),
            Mount("/messages/", app=sse.handle_post_message),
        ]
    )
    
    # Run with proxy header support for Azure Container Apps
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8080,
        log_level="info",
        proxy_headers=True,
        forwarded_allow_ips="*"
    )
