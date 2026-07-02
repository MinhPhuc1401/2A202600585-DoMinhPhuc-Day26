# SQLite Database MCP Server (FastMCP)

This project is a Model Context Protocol (MCP) server built with Python and [FastMCP](https://gofastmcp.com/) that exposes a SQLite database through specific tools (`search`, `insert`, `aggregate`) and dynamic schema resources.

---

## Project Structure

```text
implementation/
  sqlite_lab.db       # SQLite Database containing seeded tables
  db.py               # Database Adapter with strict input validation
  init_db.py          # Database Schema initialization and seeding
  mcp_server.py       # FastMCP Server registering Tools & Resources
  verify_server.py    # Command Line sanity/verification test script
  start_inspector.bat # Batch helper script to run MCP Inspector on Windows
  tests/
    test_server.py    # Unit tests for tools, resources, and validations
```

---

## Data Model

The server initializes with a relational student database:
- **`students`**: Contains `id` (PK), `name`, `email`, `cohort`, `score`.
- **`courses`**: Contains `id` (PK), `title`, `instructor`.
- **`enrollments`**: Contains `id` (PK), `student_id` (FK), `course_id` (FK), `grade`.

---

## Exposed MCP Interface

### Tools

1. **`search(table, filters, columns, limit, offset, order_by, descending)`**
   - Query records with parameterization.
   - Input filters can be a list of filter dicts (e.g. `[{"column": "cohort", "operator": "=", "value": "A1"}]`) or simple key-value dictionary.
   - Supports: `=`, `!=`, `>`, `<`, `>=`, `<=`, `LIKE`, `IN`.

2. **`insert(table, values)`**
   - Insert new records into any table.
   - Rejects empty values and returns the complete inserted row (with ID).

3. **`aggregate(table, metric, column, filters, group_by)`**
   - Compute aggregate metrics: `count`, `avg`, `sum`, `min`, `max`.
   - Supports group by columns and optional filters.

### Resources

- **`schema://database`**: Exposes the entire database schema (all tables, columns, constraints) in JSON format.
- **`schema://table/{table_name}`**: Exposes the schema description of a single table.

---

## Security & Validation

All dynamic inputs (table name, column names, sorting keys, filter keys, aggregate functions) are checked against a live schema whitelist before query execution. Parameterized queries (`?`) are strictly used for filter values and paging to prevent **SQL Injection**.

---

## Setup & Execution Instructions

### Prerequisites
- Python 3.10+
- Node.js (for MCP Inspector)

### 1. Installation
Create virtual environment and install packages:
```powershell
python -m venv .venv
.venv\Scripts\pip install fastmcp pytest
```

### 2. Initialize Database
Create and seed the SQLite database:
```powershell
.venv\Scripts\python implementation/init_db.py
```

### 3. Run Automated Tests
Run unit tests verifying tools, validations, and resource schema structures:
```powershell
.venv\Scripts\pytest implementation/tests/
```

### 4. Run Manual Verification Script
Run the built-in sanity checks:
```powershell
.venv\Scripts\python implementation/verify_server.py
```

---

## How to Test with MCP Clients

### Option A: MCP Inspector (Recommended for GUI Debugging)
Run the inspector batch script:
```powershell
implementation\start_inspector.bat
```
This runs the local `@modelcontextprotocol/inspector` command using your `.venv` python instance. Open the URL provided in the console to interactively test tools and resources.

### Option B: Gemini CLI
Add the server to Gemini CLI:
```powershell
gemini mcp add sqlite-lab c:\Users\Admin\OneDrive\Desktop\Lab\Day26-Track3-MCP-tool-integration\.venv\Scripts\python.exe c:\Users\Admin\OneDrive\Desktop\Lab\Day26-Track3-MCP-tool-integration\implementation\mcp_server.py --description "SQLite lab FastMCP server" --timeout 10000
```
Verify the connection and run a test query:
```powershell
gemini mcp list
gemini --allowed-mcp-server-names sqlite-lab --yolo -p "Use the sqlite-lab MCP server and show me the top 2 students by score."
```

### Option C: Claude Code
Create a `.mcp.json` file in the appropriate directory or run `claude mcp add`:
```json
{
  "mcpServers": {
    "sqlite-lab": {
      "type": "stdio",
      "command": "c:\\Users\\Admin\\OneDrive\Desktop\\Lab\\Day26-Track3-MCP-tool-integration\\.venv\\Scripts\\python.exe",
      "args": [
        "c:\\Users\\Admin\\OneDrive\\Desktop\\Lab\\Day26-Track3-MCP-tool-integration\\implementation\\mcp_server.py"
      ]
    }
  }
}
```