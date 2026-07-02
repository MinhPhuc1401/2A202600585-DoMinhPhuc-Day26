import sqlite3
import os

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    cohort TEXT NOT NULL,
    score REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    instructor TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS enrollments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    grade TEXT NOT NULL,
    FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY(course_id) REFERENCES courses(id) ON DELETE CASCADE
);
"""

SEED_SQL = """
-- Seed students
INSERT OR IGNORE INTO students (id, name, email, cohort, score) VALUES
(1, 'Alice Nguyen', 'alice@example.com', 'A1', 9.2),
(2, 'Bob Tran', 'bob@example.com', 'A1', 8.5),
(3, 'Charlie Le', 'charlie@example.com', 'A2', 7.8),
(4, 'Diana Pham', 'diana@example.com', 'A2', 9.5),
(5, 'Ethan Vu', 'ethan@example.com', 'B1', 6.4);

-- Seed courses
INSERT OR IGNORE INTO courses (id, title, instructor) VALUES
(1, 'Introduction to Computer Science', 'Dr. Anh'),
(2, 'Database Management Systems', 'Prof. Binh'),
(3, 'Machine Learning Basics', 'Dr. Cuong');

-- Seed enrollments
INSERT OR IGNORE INTO enrollments (id, student_id, course_id, grade) VALUES
(1, 1, 1, 'A+'),
(2, 1, 2, 'A'),
(3, 2, 1, 'B+'),
(4, 3, 2, 'B'),
(5, 4, 3, 'A+'),
(6, 5, 1, 'C');
"""

def create_database(db_path="sqlite_lab.db"):
    # Ensure directory exists if needed
    db_dir = os.path.dirname(db_path)
    if db_dir and not os.path.exists(db_dir):
        os.makedirs(db_dir)
        
    print(f"Connecting to database at: {db_path}")
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        
        print("Enabling foreign key constraints...")
        cursor.execute("PRAGMA foreign_keys = ON;")
        
        print("Executing schema SQL...")
        cursor.executescript(SCHEMA_SQL)
        
        print("Executing seed SQL...")
        cursor.executescript(SEED_SQL)
        
        conn.commit()
        print("Database initialized successfully!")
    except Exception as e:
        conn.rollback()
        print(f"Error initializing database: {e}")
        raise e
    finally:
        conn.close()
    return db_path

if __name__ == "__main__":
    create_database("implementation/sqlite_lab.db")
