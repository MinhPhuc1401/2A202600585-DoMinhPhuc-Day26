import os
import sys
import pytest
import json

# Ensure implementation folder is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db import SQLiteAdapter, ValidationError
from mcp_server import search, insert, aggregate, database_schema, table_schema

# We can use a test database for testing, or use the existing sqlite_lab.db.
# Let's verify using the existing database to keep it simple, but use transactional/repeatable values.
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sqlite_lab.db")

def test_list_tables():
    adapter = SQLiteAdapter(DB_PATH)
    tables = adapter.list_tables()
    assert "students" in tables
    assert "courses" in tables
    assert "enrollments" in tables

def test_search_valid():
    # Call the tool function directly
    res_str = search(
        table="students",
        filters=[{"column": "cohort", "operator": "=", "value": "A1"}],
        order_by="score",
        descending=True
    )
    res = json.loads(res_str)
    assert res["table"] == "students"
    assert res["count"] >= 2
    # Check ordering descending
    scores = [r["score"] for r in res["results"]]
    assert scores == sorted(scores, reverse=True)

def test_search_invalid_table():
    with pytest.raises(ValueError) as exc_info:
        search(table="ghost_table")
    assert "Validation Error" in str(exc_info.value)

def test_search_invalid_column():
    with pytest.raises(ValueError) as exc_info:
        search(table="students", columns=["fake_column"])
    assert "Validation Error" in str(exc_info.value)

def test_insert_valid():
    # Insert with unique email using timestamp or unique key
    import time
    unique_email = f"student_{time.time()}@example.com"
    payload = {
        "name": "Test Student",
        "email": unique_email,
        "cohort": "B2",
        "score": 7.5
    }
    res_str = insert(table="students", values=payload)
    res = json.loads(res_str)
    assert res["status"] == "success"
    assert res["inserted_row"]["name"] == "Test Student"
    assert res["inserted_row"]["email"] == unique_email
    assert "id" in res["inserted_row"]

def test_insert_invalid_empty():
    with pytest.raises(ValueError) as exc_info:
        insert(table="students", values={})
    assert "Validation Error" in str(exc_info.value)

def test_aggregate_valid():
    res_str = aggregate(
        table="students",
        metric="avg",
        column="score",
        group_by="cohort"
    )
    res = json.loads(res_str)
    assert res["table"] == "students"
    assert res["metric"] == "avg"
    assert len(res["results"]) >= 1
    # Check that cohort is in results keys
    assert "cohort" in res["results"][0]
    assert "value" in res["results"][0]

def test_aggregate_invalid_metric():
    with pytest.raises(ValueError) as exc_info:
        aggregate(table="students", metric="invalid_metric", column="score")
    assert "Validation Error" in str(exc_info.value)

def test_resources():
    db_schema_str = database_schema()
    schema = json.loads(db_schema_str)
    assert "students" in schema
    assert "courses" in schema
    assert "enrollments" in schema
    
    table_schema_str = table_schema("students")
    t_schema = json.loads(table_schema_str)
    assert "students" in t_schema
    assert len(t_schema["students"]) >= 4
