@echo off
echo Starting MCP Inspector...
set NPM_CONFIG_CACHE=%CD%\.npm-cache
npx -y @modelcontextprotocol/inspector .venv\Scripts\python.exe implementation\mcp_server.py
