from flask import Flask, render_template, request, redirect
import mysql.connector

app = Flask(__name__)

# ------------------ MySQL CONNECTION ------------------
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Crime@2025",
    database="crime_project"
)
# buffered=True lets us safely reuse the cursor
cursor = db.cursor(buffered=True)

# ======================================================
# ===============       ROUTES        ==================
# ======================================================

# ------------------  Home  ------------------
@app.route('/')
def home():
    return render_template('home.html')

# ------------------  Login  ------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        cursor.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s",
            (username, password)
        )
        if cursor.fetchone():
            return redirect('/')
        return render_template('login.html', error="Invalid credentials")
    return render_template('login.html')

# ------------------  Signup  ------------------
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        try:
            cursor.execute(
                "INSERT INTO users (username, password) VALUES (%s, %s)",
                (username, password)
            )
            db.commit()
            return redirect('/login')
        except mysql.connector.Error:
            # Duplicate username, etc.
            return render_template('signup.html', error="Username already exists.")
    return render_template('signup.html')

# ------------------  Crimes  ------------------
@app.route('/crimes')
def crimes():
    cursor.execute("SELECT * FROM crimes")
    crimes = cursor.fetchall()
    return render_template('crimes.html', crimes=crimes)

@app.route('/add_crime', methods=['POST'])
def add_crime():
    crime_type = request.form['crime_type']
    description = request.form['description']
    date        = request.form['date']
    cursor.execute(
        "INSERT INTO crimes (crime_type, description, date) VALUES (%s, %s, %s)",
        (crime_type, description, date)
    )
    db.commit()
    return redirect('/crimes')

@app.route('/delete_crime/<int:id>')
def delete_crime(id):
    # remove orphaned criminals first (optional business rule)
    cursor.execute("DELETE FROM criminals WHERE crime_id = %s", (id,))
    db.commit()
    cursor.execute("DELETE FROM crimes WHERE id = %s", (id,))
    db.commit()
    return redirect('/crimes')

# ------------------  Criminals  ------------------
def _fetch_criminals_and_crimes():
    """Utility: returns (criminals, crimes) lists used by several routes."""
    cursor.execute("""
        SELECT criminals.id, criminals.name, crimes.crime_type
        FROM criminals
        JOIN crimes ON criminals.crime_id = crimes.id
    """)
    criminals = cursor.fetchall()

    cursor.execute("SELECT id, crime_type FROM crimes")
    crimes = cursor.fetchall()
    return criminals, crimes

@app.route('/criminals')
def criminals():
    criminals, crimes = _fetch_criminals_and_crimes()
    return render_template('criminals.html', criminals=criminals, crimes=crimes)

@app.route('/add_criminal', methods=['POST'])
def add_criminal():
    name     = request.form.get('name')
    crime_id = request.form.get('crime_id')

    criminals, crimes = _fetch_criminals_and_crimes()

    # Validation
    if not name or not crime_id:
        return render_template(
            'criminals.html',
            criminals=criminals, crimes=crimes,
            error="All fields are required."
        )

    try:
        cursor.execute(
            "INSERT INTO criminals (name, crime_id) VALUES (%s, %s)",
            (name, crime_id)
        )
        db.commit()
        # refresh the lists to include the newly created record
        criminals, crimes = _fetch_criminals_and_crimes()
        return render_template(
            'criminals.html',
            criminals=criminals, crimes=crimes,
            success="Criminal added successfully."
        )
    except mysql.connector.Error as e:
        return render_template(
            'criminals.html',
            criminals=criminals, crimes=crimes,
            error=f"Database error: {e.msg}"
        )

@app.route('/delete_criminal/<int:id>')
def delete_criminal(id):
    # Check foreign-key dependency with cases
    cursor.execute("SELECT 1 FROM cases WHERE criminal_id = %s LIMIT 1", (id,))
    if cursor.fetchone():
        criminals, crimes = _fetch_criminals_and_crimes()
        return render_template(
            'criminals.html',
            criminals=criminals, crimes=crimes,
            error="Cannot delete: criminal is linked to existing case(s)."
        )

    try:
        cursor.execute("DELETE FROM criminals WHERE id = %s", (id,))
        db.commit()
        return redirect('/criminals')
    except mysql.connector.Error as e:
        criminals, crimes = _fetch_criminals_and_crimes()
        return render_template(
            'criminals.html',
            criminals=criminals, crimes=crimes,
            error=f"Error deleting criminal: {e.msg}"
        )

# ------------------  Officers  ------------------
@app.route('/officers')
def officers():
    cursor.execute("SELECT * FROM officers")
    officers = cursor.fetchall()
    return render_template('officers.html', officers=officers)

@app.route('/add_officer', methods=['POST'])
def add_officer():
    name = request.form['name']
    rank = request.form['rank']
    cursor.execute(
        "INSERT INTO officers (name, rank) VALUES (%s, %s)",
        (name, rank)
    )
    db.commit()
    return redirect('/officers')

@app.route('/delete_officer/<int:id>')
def delete_officer(id):
    cursor.execute("DELETE FROM officers WHERE id = %s", (id,))
    db.commit()
    return redirect('/officers')

# ------------------  Cases  ------------------
@app.route('/cases')
def cases():
    cursor.execute("""
        SELECT cases.id, cases.title,
               officers.name  AS officer_name,
               criminals.name AS criminal_name,
               cases.status
        FROM cases
        JOIN officers  ON cases.officer_id  = officers.id
        JOIN criminals ON cases.criminal_id = criminals.id
    """)
    cases = cursor.fetchall()

    cursor.execute("SELECT id, name FROM officers")
    officers = cursor.fetchall()
    cursor.execute("SELECT id, name FROM criminals")
    criminals = cursor.fetchall()
    return render_template(
        'cases.html',
        cases=cases, officers=officers, criminals=criminals
    )

@app.route('/add_case', methods=['POST'])
def add_case():
    title       = request.form['title']
    officer_id  = request.form['officer_id']
    criminal_id = request.form['criminal_id']
    status      = request.form['status']
    cursor.execute(
        "INSERT INTO cases (title, officer_id, criminal_id, status) "
        "VALUES (%s, %s, %s, %s)",
        (title, officer_id, criminal_id, status)
    )
    db.commit()
    return redirect('/cases')

@app.route('/delete_case/<int:id>')
def delete_case(id):
    cursor.execute("DELETE FROM cases WHERE id = %s", (id,))
    db.commit()
    return redirect('/cases')

# ------------------  Main entry  ------------------
if __name__ == '__main__':
    app.run(debug=True)
