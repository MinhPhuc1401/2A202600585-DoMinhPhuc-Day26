from db import SQLiteAdapter, ValidationError
import json

def run_verification():
    adapter = SQLiteAdapter("implementation/sqlite_lab.db")
    
    print("=== Test 1: List Tables ===")
    tables = adapter.list_tables()
    print(f"Tables: {tables}\n")
    
    print("=== Test 2: Get Table Schema ===")
    schema = adapter.get_table_schema("students")
    print(json.dumps(schema, indent=2))
    print()
    
    print("=== Test 3: Search Students (Cohort A1) ===")
    res_search = adapter.search(
        table="students",
        filters=[{"column": "cohort", "operator": "=", "value": "A1"}],
        order_by="score",
        descending=True
    )
    print(json.dumps(res_search, indent=2))
    print()
    
    print("=== Test 4: Insert Student ===")
    new_student = {
        "name": "Fiona Ly",
        "email": "fiona@example.com",
        "cohort": "B1",
        "score": 8.7
    }
    # To make test repeatable, delete first if exists
    # we can run insert. Since we don't have a direct delete tool exposed, let's catch the IntegrityError if email duplicate
    try:
        inserted = adapter.insert("students", new_student)
        print("Inserted successfully:")
        print(json.dumps(inserted, indent=2))
    except ValidationError as e:
        print(f"Insert validation caught (likely duplicate email from previous runs): {e}")
    print()
        
    print("=== Test 5: Aggregate Average Score by Cohort ===")
    res_agg = adapter.aggregate(
        table="students",
        metric="avg",
        column="score",
        group_by="cohort"
    )
    print(json.dumps(res_agg, indent=2))
    print()
    
    print("=== Test 6: Expect Failure - Invalid Table ===")
    try:
        adapter.search(table="non_existent_table")
        print("FAIL: Expected ValidationError but search succeeded.")
    except ValidationError as e:
        print(f"SUCCESS: Caught expected ValidationError: {e}")
    print()

    print("=== Test 7: Expect Failure - Invalid Column ===")
    try:
        adapter.search(table="students", columns=["non_existent_column"])
        print("FAIL: Expected ValidationError but search succeeded.")
    except ValidationError as e:
        print(f"SUCCESS: Caught expected ValidationError: {e}")
    print()

if __name__ == "__main__":
    run_verification()
