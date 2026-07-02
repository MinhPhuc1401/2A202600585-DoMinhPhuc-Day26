import sqlite3
import os

class ValidationError(Exception):
    """Raised when a request cannot be safely executed or validation fails."""
    pass

class SQLiteAdapter:
    def __init__(self, db_path="implementation/sqlite_lab.db"):
        self.db_path = db_path
        
    def _get_conn(self):
        if not os.path.exists(self.db_path):
            raise ValidationError(f"Database file not found at: {self.db_path}. Please initialize the database first.")
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def list_tables(self):
        """Query sqlite_master and return non-internal user tables."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
            tables = [row["name"] for row in cursor.fetchall()]
            return tables
        finally:
            conn.close()

    def get_table_schema(self, table):
        """Run PRAGMA table_info(table) and return list of dicts with column info."""
        # Note: We must validate the table name first because PRAGMA doesn't support parameterized inputs.
        # But we do not use validate_table here to avoid recursion, or we validate against a schema query.
        tables = self.list_tables()
        if table not in tables:
            raise ValidationError(f"Table '{table}' does not exist in the database.")
            
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(f"PRAGMA table_info({table});")
            columns = []
            for row in cursor.fetchall():
                columns.append({
                    "cid": row["cid"],
                    "name": row["name"],
                    "type": row["type"],
                    "notnull": bool(row["notnull"]),
                    "dflt_value": row["dflt_value"],
                    "pk": bool(row["pk"])
                })
            return columns
        finally:
            conn.close()

    def get_full_schema(self):
        """Get the schema of all user tables in the database."""
        schema = {}
        for table in self.list_tables():
            schema[table] = self.get_table_schema(table)
        return schema

    def validate_table(self, table):
        """Check if table exists in active schema."""
        tables = self.list_tables()
        if table not in tables:
            raise ValidationError(f"Invalid table name: '{table}'. Allowed tables: {tables}")

    def validate_columns(self, table, columns):
        """Check if all columns exist in the table's schema."""
        schema_cols = {col["name"] for col in self.get_table_schema(table)}
        invalid_cols = [c for c in columns if c not in schema_cols]
        if invalid_cols:
            raise ValidationError(f"Invalid column(s) for table '{table}': {invalid_cols}. Available columns: {list(schema_cols)}")

    def _normalize_filters(self, filters):
        """
        Normalize filters to a list of dicts: [{"column": ..., "operator": ..., "value": ...}]
        Supports:
        - A dict: {"col1": "val1", "col2": "val2"} -> equality filters
        - A list of dicts
        """
        normalized = []
        if not filters:
            return normalized
            
        if isinstance(filters, dict):
            for col, val in filters.items():
                normalized.append({
                    "column": col,
                    "operator": "=",
                    "value": val
                })
        elif isinstance(filters, list):
            for f in filters:
                if not isinstance(f, dict) or "column" not in f or "operator" not in f or "value" not in f:
                    raise ValidationError("Each filter in list must be a dict containing 'column', 'operator', and 'value' keys.")
                normalized.append(f)
        else:
            raise ValidationError("Filters must be a dict or a list of dicts.")
            
        return normalized

    def search(self, table, columns=None, filters=None, limit=20, offset=0, order_by=None, descending=False):
        """
        Search table with safe validation and parameterization.
        """
        self.validate_table(table)
        
        # Standardize columns to fetch
        table_cols = [c["name"] for c in self.get_table_schema(table)]
        if not columns:
            columns = table_cols
        else:
            if isinstance(columns, str):
                columns = [columns]
            self.validate_columns(table, columns)
            
        # Parse and validate filters
        normalized_filters = self._normalize_filters(filters)
        where_parts = []
        params = []
        allowed_operators = {"=", "!=", ">", "<", ">=", "<=", "LIKE", "IN"}
        
        for f in normalized_filters:
            col = f["column"]
            op = f["operator"].upper()
            val = f["value"]
            
            # Validate column
            self.validate_columns(table, [col])
            
            # Validate operator
            if op not in allowed_operators:
                raise ValidationError(f"Unsupported filter operator: '{op}'. Supported: {list(allowed_operators)}")
                
            if op == "IN":
                if not isinstance(val, (list, tuple)):
                    raise ValidationError("Value for 'IN' operator must be a list or a tuple.")
                if not val:
                    # Empty IN clause is always false
                    where_parts.append("1 = 0")
                else:
                    placeholders = ", ".join(["?"] * len(val))
                    where_parts.append(f"{col} IN ({placeholders})")
                    params.extend(val)
            else:
                where_parts.append(f"{col} {op} ?")
                params.append(val)
                
        # Validate order_by
        if order_by:
            self.validate_columns(table, [order_by])
            direction = "DESC" if descending else "ASC"
            order_clause = f" ORDER BY {order_by} {direction}"
        else:
            order_clause = ""
            
        # Pagination validation
        if not isinstance(limit, int) or limit < 0:
            raise ValidationError("Limit must be a non-negative integer.")
        if not isinstance(offset, int) or offset < 0:
            raise ValidationError("Offset must be a non-negative integer.")
            
        # Build SQL safely since table and columns are strictly whitelisted/validated
        safe_cols = ", ".join(columns)
        where_clause = " WHERE " + " AND ".join(where_parts) if where_parts else ""
        limit_clause = " LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        sql = f"SELECT {safe_cols} FROM {table}{where_clause}{order_clause}{limit_clause}"
        
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            rows = [dict(row) for row in cursor.fetchall()]
            return {
                "table": table,
                "columns": columns,
                "count": len(rows),
                "limit": limit,
                "offset": offset,
                "results": rows
            }
        finally:
            conn.close()

    def insert(self, table, values):
        """
        Insert record into table with parameterization.
        """
        self.validate_table(table)
        
        if not values or not isinstance(values, dict):
            raise ValidationError("Insert values must be a non-empty dictionary.")
            
        self.validate_columns(table, values.keys())
        
        # Build statement
        cols = list(values.keys())
        safe_cols = ", ".join(cols)
        placeholders = ", ".join(["?"] * len(cols))
        sql = f"INSERT INTO {table} ({safe_cols}) VALUES ({placeholders})"
        params = list(values.values())
        
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            row_id = cursor.lastrowid
            conn.commit()
            
            # Fetch the row back using the rowid (universally available in SQLite unless WITHOUT ROWID)
            cursor.execute(f"SELECT * FROM {table} WHERE rowid = ?;", (row_id,))
            inserted_row = dict(cursor.fetchone())
            return inserted_row
        except sqlite3.IntegrityError as e:
            conn.rollback()
            raise ValidationError(f"Database integrity error on insert: {e}")
        finally:
            conn.close()

    def aggregate(self, table, metric, column=None, filters=None, group_by=None):
        """
        Perform an aggregate query.
        """
        self.validate_table(table)
        
        allowed_metrics = {"count", "avg", "sum", "min", "max"}
        metric = metric.lower()
        if metric not in allowed_metrics:
            raise ValidationError(f"Unsupported aggregate metric: '{metric}'. Supported: {list(allowed_metrics)}")
            
        if metric != "count" and not column:
            raise ValidationError(f"Column is required for aggregate metric '{metric}'.")
            
        if column:
            self.validate_columns(table, [column])
            
        # Standardize metric expression
        if metric == "count" and not column:
            expr = "COUNT(*)"
        else:
            expr = f"{metric.upper()}({column})"
            
        # Parse and validate group_by
        safe_group_by_cols = []
        if group_by:
            if isinstance(group_by, str):
                group_by = [group_by]
            elif not isinstance(group_by, list):
                raise ValidationError("Group_by must be a string or a list of strings.")
            self.validate_columns(table, group_by)
            safe_group_by_cols = group_by
            
        # Build SELECT clause
        select_cols = [f"{expr} AS value"] + safe_group_by_cols
        select_clause = ", ".join(select_cols)
        
        # Parse and validate filters
        normalized_filters = self._normalize_filters(filters)
        where_parts = []
        params = []
        allowed_operators = {"=", "!=", ">", "<", ">=", "<=", "LIKE", "IN"}
        
        for f in normalized_filters:
            col = f["column"]
            op = f["operator"].upper()
            val = f["value"]
            self.validate_columns(table, [col])
            if op not in allowed_operators:
                raise ValidationError(f"Unsupported filter operator: '{op}'.")
                
            if op == "IN":
                if not isinstance(val, (list, tuple)):
                    raise ValidationError("Value for 'IN' operator must be a list or a tuple.")
                if not val:
                    where_parts.append("1 = 0")
                else:
                    placeholders = ", ".join(["?"] * len(val))
                    where_parts.append(f"{col} IN ({placeholders})")
                    params.extend(val)
            else:
                where_parts.append(f"{col} {op} ?")
                params.append(val)
                
        where_clause = " WHERE " + " AND ".join(where_parts) if where_parts else ""
        group_clause = " GROUP BY " + ", ".join(safe_group_by_cols) if safe_group_by_cols else ""
        
        sql = f"SELECT {select_clause} FROM {table}{where_clause}{group_clause};"
        
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            rows = [dict(row) for row in cursor.fetchall()]
            return {
                "table": table,
                "metric": metric,
                "column": column,
                "group_by": group_by,
                "results": rows
            }
        finally:
            conn.close()
