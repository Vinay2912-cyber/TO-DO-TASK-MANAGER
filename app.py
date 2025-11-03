from flask import Flask, render_template, request, redirect, url_for, flash, Response, jsonify
import sqlite3
import csv
import io
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = "replace_with_some_random_string"

DB = "tasks.db"

def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            priority TEXT DEFAULT 'Medium',
            category TEXT DEFAULT 'General',
            deadline TEXT,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        )
    ''')
    conn.commit()
    conn.close()

def query_db(query, args=(), fetch=True):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, args)
    if fetch:
        rows = cur.fetchall()
    else:
        rows = None
    conn.commit()
    conn.close()
    return rows

init_db()

@app.route('/')
def index():
    q = request.args.get('q', '').strip()
    filter_status = request.args.get('filter', '')
    filter_priority = request.args.get('priority', '')
    filter_category = request.args.get('category', '')
    sql = "SELECT * FROM tasks"
    where = []
    params = []
    if q:
        where.append("task LIKE ?")
        params.append(f"%{q}%")
    if filter_status:
        where.append("status = ?")
        params.append(filter_status)
    if filter_priority:
        where.append("priority = ?")
        params.append(filter_priority)
    if filter_category:
        where.append("category = ?")
        params.append(filter_category)
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY created_at DESC"
    tasks = query_db(sql, params)

    # Gather unique priorities and categories for filter dropdowns
    priorities = ['Low', 'Medium', 'High']
    categories = [row['category'] for row in query_db("SELECT DISTINCT category FROM tasks")]
    total = len(tasks)
    done_count = sum(1 for t in tasks if t['status'] == 'Done')
    percent = round((done_count / total * 100), 1) if total else 0
    return render_template('index.html', tasks=tasks, q=q, filter_status=filter_status,
                           priorities=priorities, filter_priority=filter_priority,
                           categories=categories, filter_category=filter_category,
                           total=total, done_count=done_count, percent=percent)

@app.route('/add', methods=['POST'])
def add():
    task = request.form.get('task', '').strip()
    priority = request.form.get('priority', 'Medium')
    category = request.form.get('category', 'General').strip() or 'General'
    deadline = request.form.get('deadline') or None
    if not task:
        flash("Please enter a task.", "danger")
        return redirect(url_for('index'))
    query_db("INSERT INTO tasks (task, priority, category, deadline) VALUES (?, ?, ?, ?)",
             (task, priority, category, deadline), fetch=False)
    flash("Task added.", "success")
    return redirect(url_for('index'))

@app.route('/done/<int:task_id>')
def done(task_id):
    query_db("UPDATE tasks SET status='Done' WHERE id=?", (task_id,), fetch=False)
    flash("Marked done.", "success")
    return redirect(url_for('index'))

@app.route('/delete/<int:task_id>')
def delete(task_id):
    query_db("DELETE FROM tasks WHERE id=?", (task_id,), fetch=False)
    flash("Deleted task.", "warning")
    return redirect(url_for('index'))

@app.route('/export')
def export():
    rows = query_db("SELECT id, task, status, priority, category, deadline, created_at FROM tasks ORDER BY created_at DESC")
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['ID', 'Task', 'Status', 'Priority', 'Category', 'Deadline', 'Created At'])
    for r in rows:
        cw.writerow([r['id'], r['task'], r['status'], r['priority'], r['category'], r['deadline'], r['created_at']])
    output = si.getvalue()
    si.close()
    return Response(output, mimetype="text/csv", headers={"Content-Disposition":"attachment;filename=tasks_export.csv"})

# Dashboard data endpoint (used by dashboard page to draw charts)
@app.route('/api/stats')
def api_stats():
    # status counts
    status_rows = query_db("SELECT status, COUNT(*) as cnt FROM tasks GROUP BY status")
    status_counts = {r['status']: r['cnt'] for r in status_rows}
    # priority counts
    pri_rows = query_db("SELECT priority, COUNT(*) as cnt FROM tasks GROUP BY priority")
    priority_counts = {r['priority']: r['cnt'] for r in pri_rows}
    # category counts
    cat_rows = query_db("SELECT category, COUNT(*) as cnt FROM tasks GROUP BY category")
    category_counts = {r['category']: r['cnt'] for r in cat_rows}
    # tasks created per day (last 14 days)
    days = []
    counts = []
    for n in range(13, -1, -1):
        day = (datetime.now() - timedelta(days=n)).date().isoformat()
        drows = query_db("SELECT COUNT(*) as cnt FROM tasks WHERE date(created_at) = ?", (day,))
        cnt = drows[0]['cnt'] if drows else 0
        days.append(day)
        counts.append(cnt)
    return {
        "status_counts": status_counts,
        "priority_counts": priority_counts,
        "category_counts": category_counts,
        "days": days,
        "day_counts": counts
    }

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

if __name__ == '__main__':
    app.run(debug=True)
