import os, sqlite3, uuid
from flask import Flask, request, jsonify, send_from_directory, render_template_string
from werkzeug.utils import secure_filename

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
UPLOADS = os.path.join(BASE, "uploads")
DB = os.path.join(BASE, "app.db")
ALLOWED = {"pdf","doc","docx","png","jpg","jpeg"}

app = Flask(__name__, static_folder=ROOT, static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""CREATE TABLE IF NOT EXISTS opportunities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        type TEXT NOT NULL,
        description TEXT,
        deadline TEXT
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS contacts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT NOT NULL,
        message TEXT,
        attachment TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    try:
        conn.execute("ALTER TABLE contacts ADD COLUMN attachment TEXT")
    except sqlite3.OperationalError:
        pass
    conn.execute("""CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        phone TEXT,
        opportunity_id INTEGER,
        message TEXT,
        cv_path TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()
    conn.close()

init_db()

def allowed(filename):
    return "." in filename and filename.rsplit(".",1)[1].lower() in ALLOWED

@app.route("/api/opportunities")
def opportunities():
    conn = get_db()
    rows = conn.execute("SELECT * FROM opportunities ORDER BY id").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/api/apply", methods=["POST"])
def apply():
    name = request.form.get("name","").strip()
    email = request.form.get("email","").strip()
    phone = request.form.get("phone","").strip()
    opp_id = request.form.get("opportunity_id")
    message = request.form.get("message","").strip()
    if not name or not email:
        return jsonify({"error":"name and email required"}), 400
    cv_path = None
    if "cv" in request.files:
        f = request.files["cv"]
        if f and f.filename and allowed(f.filename):
            ext = f.filename.rsplit(".",1)[1].lower()
            fname = secure_filename(f"{uuid.uuid4().hex}.{ext}")
            f.save(os.path.join(UPLOADS, fname))
            cv_path = fname
    conn = get_db()
    conn.execute("INSERT INTO applications (name,email,phone,opportunity_id,message,cv_path) VALUES (?,?,?,?,?,?)",
                 (name,email,phone,opp_id if opp_id else None,message,cv_path))
    conn.commit()
    conn.close()
    return jsonify({"status":"ok","message":"Application submitted"})

@app.route("/api/applications")
def applications():
    conn = get_db()
    rows = conn.execute("""SELECT a.*, o.title AS opportunity_title FROM applications a
                          LEFT JOIN opportunities o ON a.opportunity_id=o.id ORDER BY a.id DESC""").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route("/admin")
def admin():
    conn = get_db()
    rows = conn.execute("""SELECT a.*, o.title AS opportunity_title FROM applications a
                          LEFT JOIN opportunities o ON a.opportunity_id=o.id ORDER BY a.id DESC""").fetchall()
    msgs = conn.execute("SELECT * FROM contacts ORDER BY id DESC").fetchall()
    conn.close()
    html = """<!doctype html><html><head><meta charset=utf-8><title>GDCI Admin</title>
    <style>body{font-family:Arial;padding:20px;background:#f5f7fa}table{border-collapse:collapse;width:100%;background:#fff}th,td{border:1px solid #ddd;padding:8px;text-align:left;vertical-align:top;word-break:break-word}th{background:#1f71b3;color:#fff}h1{color:#1f71b3}a{color:#1f71b3}.bar{margin-bottom:18px}</style></head><body>
    <div class="bar"><a href="/">Back to site</a> · <a href="/admin/contacts.csv">Export messages CSV</a> · <a href="/admin/applications.csv">Export applications CSV</a></div>
    <h1>Contact messages</h1>
    <table><tr><th>ID</th><th>Name</th><th>Email</th><th>Message</th><th>Attachment</th><th>Date</th></tr>
    {% for m in msgs %}<tr><td>{{m['id']}}</td><td>{{m['name']}}</td><td>{{m['email']}}</td><td>{{m['message']}}</td><td>{% if m['attachment'] %}<a href="{{m['attachment']}}" target="_blank">Open</a>{% endif %}</td><td>{{m['created_at']}}</td></tr>{% endfor %}
    </table>
    <h1>Career Applications</h1>
    <table><tr><th>ID</th><th>Name</th><th>Email</th><th>Phone</th><th>Opportunity</th><th>Message</th><th>CV</th><th>Date</th></tr>
    {% for r in rows %}<tr><td>{{r['id']}}</td><td>{{r['name']}}</td><td>{{r['email']}}</td><td>{{r['phone']}}</td><td>{{r['opportunity_title']}}</td><td>{{r['message']}}</td><td>{% if r['cv_path'] %}<a href="/uploads/{{r['cv_path']}}">CV</a>{% endif %}</td><td>{{r['created_at']}}</td></tr>{% endfor %}
    </table></body></html>"""
    return render_template_string(html, rows=rows, msgs=msgs)

@app.route("/api/contacts")
def api_contacts():
    conn = get_db()
    rows = conn.execute("SELECT * FROM contacts ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

def _csv(query):
    import csv, io as _io
    conn = get_db()
    cur = conn.execute(query)
    cols = [d[0] for d in cur.description]
    out = _io.StringIO()
    w = csv.writer(out)
    w.writerow(cols)
    for row in cur.fetchall():
        w.writerow(list(row))
    conn.close()
    from flask import Response
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=export.csv"})

@app.route("/admin/contacts.csv")
def contacts_csv():
    return _csv("SELECT * FROM contacts ORDER BY id DESC")

@app.route("/admin/applications.csv")
def applications_csv():
    return _csv("""SELECT a.*, o.title AS opportunity_title FROM applications a
                   LEFT JOIN opportunities o ON a.opportunity_id=o.id ORDER BY a.id DESC""")

@app.route("/uploads/<path:filename>")
def uploads(filename):
    return send_from_directory(UPLOADS, filename)

@app.route("/")
def index():
    return send_from_directory(ROOT, "index.html")

@app.route("/api/contact", methods=["POST"])
def contact():
    name = request.form.get("name","").strip()
    email = request.form.get("email","").strip()
    message = request.form.get("message","").strip()
    if not email:
        return jsonify({"error":"email required"}), 400
    att_path = None
    f = request.files.get("attachment")
    if f and f.filename:
        if allowed(f.filename):
            ext = f.filename.rsplit(".",1)[1].lower()
            fname = secure_filename(f"{uuid.uuid4().hex}.{ext}")
            os.makedirs(UPLOADS, exist_ok=True)
            f.save(os.path.join(UPLOADS, fname))
            att_path = "/uploads/" + fname
        else:
            return jsonify({"error":"Attachment must be a pdf, doc, docx, png, jpg or jpeg file."}), 400
    conn = get_db()
    conn.execute("INSERT INTO contacts (name,email,message,attachment) VALUES (?,?,?,?)", (name,email,message,att_path))
    conn.commit()
    conn.close()
    return jsonify({"status":"ok","message":"Thank you! Your message has been received. We will get back to you soon."})

@app.route("/<name>")
def page(name):
    if name == "contact":
        return send_from_directory(ROOT, "contact.html")
    if name in ("about","news"):
        return send_from_directory(ROOT, "index.html")
    if name == "research":
        return send_from_directory(ROOT, "research.html")
    if name == "partners":
        return send_from_directory(ROOT, "partners.html")
    if name in ("publications","c2501da7f8df80cbec6c1677082ed94e18da2b99dcdba580b5dac7aedb0a0e1b"):
        return send_from_directory(ROOT, "publications.html")
    if name == "careers":
        return send_from_directory(ROOT, "careers.html")
    if name == "insight":
        return send_from_directory(ROOT, "insight.html")
    if os.path.exists(os.path.join(ROOT, name)):
        return send_from_directory(ROOT, name)
    return send_from_directory(ROOT, "index.html")

@app.route("/<path:path>")
def static_files(path):
    if os.path.exists(os.path.join(ROOT, path)):
        return send_from_directory(ROOT, path)
    return "Not found", 404

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
