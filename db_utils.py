import sqlite3
import os

DB_NAME = 'university.db'

class DatabaseManager:
    def __init__(self):
        self.conn = None

    def get_connection(self):
        self.conn = sqlite3.connect(DB_NAME)
        self.conn.row_factory = sqlite3.Row
        return self.conn

    def close_connection(self):
        if self.conn:
            self.conn.close()

    def create_tables(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Table 1: Departments
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Departments (
            DeptID INTEGER PRIMARY KEY AUTOINCREMENT,
            DeptName TEXT NOT NULL,
            Location TEXT
        )
        ''')
        
        # Table 2: Students
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS Students (
            StudentID INTEGER PRIMARY KEY AUTOINCREMENT,
            Name TEXT NOT NULL,
            Email TEXT,
            GPA REAL,
            EnrollmentDate TEXT,
            DeptID INTEGER,
            FOREIGN KEY (DeptID) REFERENCES Departments(DeptID) ON DELETE SET NULL
        )
        ''')
        
        # Seed data if empty
        cursor.execute('SELECT count(*) FROM Departments')
        if cursor.fetchone()[0] == 0:
            self.seed_data(cursor)
            
        conn.commit()
        self.close_connection()

    def seed_data(self, cursor):
        departments = [
            ('Computer Science', 'Building A'),
            ('Mathematics', 'Building B'),
            ('Physics', 'Building C'),
            ('History', 'Building D') # For Right/Full join demos (maybe no students here)
        ]
        cursor.executemany('INSERT INTO Departments (DeptName, Location) VALUES (?, ?)', departments)
        
        students = [
            ('Alice Smith', 'alice@example.com', 3.8, '2023-09-01', 1),
            ('Bob Jones', 'bob@example.com', 2.5, '2023-09-01', 1),
            ('Charlie Brown', 'charlie@example.com', 3.2, '2022-09-01', 2),
            ('David Wilson', 'david@example.com', 3.9, '2021-09-01', 2),
            ('Eve White', 'eve@example.com', 3.5, '2023-09-01', None) # No department
        ]
        cursor.executemany('INSERT INTO Students (Name, Email, GPA, EnrollmentDate, DeptID) VALUES (?, ?, ?, ?, ?)', students)

    # --- CRUD Operations ---
    def execute_query(self, query, params=()):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(query, params)
            conn.commit()
            return cursor
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            # We don't close here if we want to return the cursor/rows, 
            # but usually for web apps we fetch then close. 
            pass 

    def fetch_all(self, query, params=()):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        result = cursor.fetchall()
        self.close_connection()
        return result

    def fetch_one(self, query, params=()):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(query, params)
        result = cursor.fetchone()
        self.close_connection()
        return result

    # --- Specific Requirements implementations ---
    
    # INSERT, UPDATE, DELETE are handled by generic execute_query or specific helpers below
    
    def add_student(self, name, email, gpa, date, dept_id):
        return self.execute_query("INSERT INTO Students (Name, Email, GPA, EnrollmentDate, DeptID) VALUES (?, ?, ?, ?, ?)", 
                                  (name, email, gpa, date, dept_id))

    def update_student(self, student_id, name, email, gpa, dept_id):
        return self.execute_query("UPDATE Students SET Name=?, Email=?, GPA=?, DeptID=? WHERE StudentID=?",
                                  (name, email, gpa, dept_id, student_id))
                                  
    def delete_student(self, student_id):
        return self.execute_query("DELETE FROM Students WHERE StudentID=?", (student_id,))

    def add_department(self, name, location):
        return self.execute_query("INSERT INTO Departments (DeptName, Location) VALUES (?, ?)", (name, location))
        
    def delete_department(self, dept_id):
        return self.execute_query("DELETE FROM Departments WHERE DeptID=?", (dept_id,))

    # WHERE Clauses Demos
    def search_students(self, query_type, value):
        # AND, OR, IS NULL, IN, BETWEEN, LIKE, DISTINCT handling
        clause = ""
        params = []
        
        base_query = "SELECT * FROM Students"
        
        if query_type == "LIKE":
            clause = "WHERE Name LIKE ?"
            params.append(f"%{value}%")
        elif query_type == "BETWEEN":
            # value expected as "min,max"
            try:
                min_gpa, max_gpa = map(float, value.split(','))
                clause = "WHERE GPA BETWEEN ? AND ?"
                params.extend([min_gpa, max_gpa])
            except:
                return []
        elif query_type == "IN":
            # value expected as "1,2,3"
            ids = value.split(',')
            placeholders = ','.join('?' for _ in ids)
            clause = f"WHERE DeptID IN ({placeholders})"
            params.extend(ids)
        elif query_type == "IS_NULL":
            clause = "WHERE DeptID IS NULL"
        elif query_type == "AND":
             # Example: GPA > 3.0 AND DeptID = 1
             clause = "WHERE GPA > 3.0 AND DeptID = ?"
             params.append(value)
        elif query_type == "OR":
             # Example: DeptID = ? OR GPA > 3.8 (High achievers OR Specific Dept)
             clause = "WHERE DeptID = ? OR GPA > 3.8"
             params.append(value) 
        
        final_query = f"{base_query} {clause}"
        return self.fetch_all(final_query, tuple(params))

    def get_distinct_gpas(self):
        return self.fetch_all("SELECT DISTINCT GPA FROM Students")

    # JOINs
    def get_join_data(self, join_type):
        if join_type == "INNER":
            query = """
            SELECT Students.Name, Departments.DeptName 
            FROM Students 
            INNER JOIN Departments ON Students.DeptID = Departments.DeptID
            """
        elif join_type == "LEFT":
            query = """
            SELECT Students.Name, Departments.DeptName 
            FROM Students 
            LEFT JOIN Departments ON Students.DeptID = Departments.DeptID
            """
        elif join_type == "RIGHT":
            # Emulated: Swap tables and use LEFT JOIN
            query = """
            SELECT Students.Name, Departments.DeptName 
            FROM Departments 
            LEFT JOIN Students ON Departments.DeptID = Students.DeptID
            """
        elif join_type == "FULL":
            # Emulated
            query = """
            SELECT Students.Name, Departments.DeptName 
            FROM Students 
            LEFT JOIN Departments ON Students.DeptID = Departments.DeptID
            UNION
            SELECT Students.Name, Departments.DeptName 
            FROM Departments 
            LEFT JOIN Students ON Departments.DeptID = Students.DeptID
            WHERE Students.DeptID IS NULL
            """
        else:
            return []
            
        return self.fetch_all(query)

    # Aggregates
    def get_statistics(self):
        stats = {}
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM Students")
        stats['student_count'] = cursor.fetchone()[0]
        
        cursor.execute("SELECT AVG(GPA) FROM Students")
        stats['avg_gpa'] = cursor.fetchone()[0]
        
        cursor.execute("SELECT MAX(GPA) FROM Students")
        stats['max_gpa'] = cursor.fetchone()[0]
        
        cursor.execute("SELECT MIN(GPA) FROM Students")
        stats['min_gpa'] = cursor.fetchone()[0]
        
        self.close_connection()
        return stats

