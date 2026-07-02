import os
import sys
from fastmcp import FastMCP

# Ensure the implementation folder is in path for imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from db import SQLiteAdapter, ValidationError

# Create FastMCP server
mcp = FastMCP("SQLite Lab MCP Server")

# Initialize database adapter (point to database file path relative to execution environment)
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sqlite_lab.db")
adapter = SQLiteAdapter(DB_PATH)

@mcp.tool(name="search")
def search(
    table: str,
    filters: list = None,
    columns: list = None,
    limit: int = 20,
    offset: int = 0,
    order_by: str = None,
    descending: bool = False
) -> str:
    """
    Search records from a specified database table with optional filtering, sorting, and pagination.

    Args:
        table: The name of the table to query (e.g. 'students', 'courses', 'enrollments').
        filters: Optional filters. Can be a dictionary for simple equality: {"cohort": "A1"}
                 or a list of filter dicts: [{"column": "score", "operator": ">=", "value": 8.0}].
                 Supported operators: '=', '!=', '>', '<', '>=', '<=', 'LIKE', 'IN'.
        columns: Optional list of columns to return. Default is all columns of the table.
        limit: Max number of rows to return (default 20).
        offset: Number of rows to skip for pagination (default 0).
        order_by: Optional column name to sort the results by.
        descending: Set to True to sort descending, False for ascending (default False).
    """
    try:
        results = adapter.search(
            table=table,
            columns=columns,
            filters=filters,
            limit=limit,
            offset=offset,
            order_by=order_by,
            descending=descending
        )
        import json
        return json.dumps(results, indent=2)
    except ValidationError as e:
        raise ValueError(f"Validation Error: {e}")
    except Exception as e:
        raise Exception(f"Internal Database Error: {e}")

@mcp.tool(name="insert")
def insert(table: str, values: dict) -> str:
    """
    Insert a new row into a specified database table.

    Args:
        table: The name of the table to insert into (e.g. 'students', 'courses', 'enrollments').
        values: A dictionary of column-value pairs representing the new record.
                e.g., {"name": "Charlie Le", "email": "charlie@example.com", "cohort": "A2", "score": 7.8}
    """
    try:
        inserted_row = adapter.insert(table=table, values=values)
        import json
        return json.dumps({
            "status": "success",
            "message": f"Successfully inserted 1 row into '{table}'",
            "inserted_row": inserted_row
        }, indent=2)
    except ValidationError as e:
        raise ValueError(f"Validation Error: {e}")
    except Exception as e:
        raise Exception(f"Internal Database Error: {e}")

@mcp.tool(name="aggregate")
def aggregate(
    table: str,
    metric: str,
    column: str = None,
    filters: list = None,
    group_by: list = None
) -> str:
    """
    Perform an aggregate function (e.g., count, avg, sum, min, max) on a table, with optional filters and grouping.

    Args:
        table: The name of the table to aggregate (e.g. 'students', 'courses', 'enrollments').
        metric: The aggregate function to apply ('count', 'avg', 'sum', 'min', 'max').
        column: The column to aggregate. Required for all metrics except 'count'.
        filters: Optional filters. Can be a dict or a list of filter dicts.
        group_by: Optional list of columns (or a single column string) to group results by.
    """
    try:
        # standardizing group_by for type hints from client
        if group_by and isinstance(group_by, str):
            group_by = [group_by]
        results = adapter.aggregate(
            table=table,
            metric=metric,
            column=column,
            filters=filters,
            group_by=group_by
        )
        import json
        return json.dumps(results, indent=2)
    except ValidationError as e:
        raise ValueError(f"Validation Error: {e}")
    except Exception as e:
        raise Exception(f"Internal Database Error: {e}")

@mcp.resource("schema://database")
def database_schema() -> str:
    """
    Get the database schema including all user tables, their columns, data types, and primary key indicators.
    """
    try:
        schema = adapter.get_full_schema()
        import json
        return json.dumps(schema, indent=2)
    except Exception as e:
        raise Exception(f"Error fetching database schema: {e}")

@mcp.resource("schema://table/{table_name}")
def table_schema(table_name: str) -> str:
    """
    Get the detailed schema of a specific table in the database.
    
    Args:
        table_name: The name of the table to inspect.
    """
    try:
        schema = adapter.get_table_schema(table_name)
        import json
        return json.dumps({table_name: schema}, indent=2)
    except ValidationError as e:
        raise ValueError(f"Validation Error: {e}")
    except Exception as e:
        raise Exception(f"Error fetching schema for table '{table_name}': {e}")

if __name__ == "__main__":
    mcp.run()
