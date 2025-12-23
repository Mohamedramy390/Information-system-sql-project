from flask import Flask, render_template, request, redirect, url_for, flash
from db_utils import DatabaseManager

app = Flask(__name__)
app.secret_key = 'secret_key_for_session'
db = DatabaseManager()

# Initialize DB
with app.app_context():
    db.create_tables()

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/students', methods=['GET', 'POST'])
def students():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            db.add_student(request.form['name'], request.form['email'], 
                           request.form['gpa'], request.form['date'], 
                           request.form['dept_id'] if request.form['dept_id'] else None)
        elif action == 'delete':
            db.delete_student(request.form['id'])
        elif action == 'update':
            db.update_student(request.form['id'], request.form['name'], 
                              request.form['email'], request.form['gpa'], 
                              request.form['dept_id'] if request.form['dept_id'] else None)
        return redirect(url_for('students'))
    
    students = db.fetch_all("SELECT * FROM Students")
    depts = db.fetch_all("SELECT * FROM Departments")
    return render_template('students.html', students=students, departments=depts)

@app.route('/departments', methods=['GET', 'POST'])
def departments():
    if request.method == 'POST':
        if 'delete_id' in request.form:
            db.delete_department(request.form['delete_id'])
        else:
            db.add_department(request.form['name'], request.form['location'])
        return redirect(url_for('departments'))
        
    depts = db.fetch_all("SELECT * FROM Departments")
    return render_template('departments.html', departments=depts)

@app.route('/search', methods=['GET'])
def search():
    query_type = request.args.get('type')
    value = request.args.get('value')
    results = None
    if query_type:
        results = db.search_students(query_type, value)
    
    # Also get distinct GPAs for that demo
    distinct_gpas = db.get_distinct_gpas()
    
    return render_template('search.html', results=results, distinct_gpas=distinct_gpas)

@app.route('/joins')
def joins():
    join_type = request.args.get('type', 'INNER')
    data = db.get_join_data(join_type)
    return render_template('joins.html', data=data, current_type=join_type)

@app.route('/stats')
def stats():
    data = db.get_statistics()
    return render_template('stats.html', stats=data)

if __name__ == '__main__':
    app.run(debug=True)
