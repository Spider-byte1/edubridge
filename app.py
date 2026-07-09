import os
from datetime import datetime

from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user, login_required,
    logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"pdf", "doc", "docx", "ppt", "pptx", "txt", "png", "jpg", "jpeg"}

app = Flask(__name__)
app.config["SECRET_KEY"] = "edubridge-dev-secret-key-change-in-production"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(BASE_DIR, "instance", "edubridge.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message_category = "info"


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="student")  # student | admin
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == "admin"


class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    description = db.Column(db.String(300))
    icon = db.Column(db.String(10), default="📘")

    materials = db.relationship("Material", backref="subject", lazy=True, cascade="all, delete-orphan")
    quiz_questions = db.relationship("QuizQuestion", backref="subject", lazy=True, cascade="all, delete-orphan")


class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500))
    filename = db.Column(db.String(300))  # stored filename on disk, may be null for link-only
    external_link = db.Column(db.String(500))
    uploaded_by = db.Column(db.String(80))
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)

    progress_entries = db.relationship("Progress", backref="material", lazy=True, cascade="all, delete-orphan")


class QuizQuestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    question = db.Column(db.String(400), nullable=False)
    option_a = db.Column(db.String(200), nullable=False)
    option_b = db.Column(db.String(200), nullable=False)
    option_c = db.Column(db.String(200), nullable=False)
    option_d = db.Column(db.String(200), nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)  # 'a' | 'b' | 'c' | 'd'


class Progress(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey("material.id"), nullable=False)
    completed = db.Column(db.Boolean, default=True)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint("user_id", "material_id", name="uix_user_material"),)


class QuizResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subject.id"), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    taken_at = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ---------------------------------------------------------------------------
# Public / auth routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    subjects = Subject.query.order_by(Subject.name).all()
    material_count = Material.query.count()
    student_count = User.query.filter_by(role="student").count()
    return render_template(
        "index.html",
        subjects=subjects,
        material_count=material_count,
        student_count=student_count,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not username or not email or not password:
            flash("All fields are required.", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(username=username).first():
            flash("Username already taken.", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "danger")
            return redirect(url_for("register"))

        user = User(username=username, email=email, role="student")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash("Account created! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user)
            flash(f"Welcome back, {user.username}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard"))

        flash("Invalid username or password.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Student-facing routes
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    subjects = Subject.query.order_by(Subject.name).all()
    completed_ids = {
        p.material_id for p in Progress.query.filter_by(user_id=current_user.id, completed=True).all()
    }
    total_materials = Material.query.count()
    raw_results = (
        QuizResult.query.filter_by(user_id=current_user.id)
        .order_by(QuizResult.taken_at.desc())
        .limit(5)
        .all()
    )
    subject_names = {s.id: s.name for s in subjects}
    my_results = [
        {
            "subject_name": subject_names.get(r.subject_id, "—"),
            "score": r.score,
            "total": r.total,
            "taken_at": r.taken_at,
        }
        for r in raw_results
    ]
    return render_template(
        "dashboard.html",
        subjects=subjects,
        completed_count=len(completed_ids),
        total_materials=total_materials,
        my_results=my_results,
    )


@app.route("/subject/<int:subject_id>")
@login_required
def subject_detail(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    materials = Material.query.filter_by(subject_id=subject_id).order_by(Material.upload_date.desc()).all()
    completed_ids = {
        p.material_id for p in Progress.query.filter_by(user_id=current_user.id, completed=True).all()
    }
    question_count = QuizQuestion.query.filter_by(subject_id=subject_id).count()
    return render_template(
        "subject.html",
        subject=subject,
        materials=materials,
        completed_ids=completed_ids,
        question_count=question_count,
    )


@app.route("/material/<int:material_id>/complete")
@login_required
def mark_complete(material_id):
    material = Material.query.get_or_404(material_id)
    existing = Progress.query.filter_by(user_id=current_user.id, material_id=material_id).first()
    if not existing:
        db.session.add(Progress(user_id=current_user.id, material_id=material_id, completed=True))
        db.session.commit()
        flash(f'Marked "{material.title}" as completed.', "success")
    return redirect(url_for("subject_detail", subject_id=material.subject_id))


@app.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=False)


@app.route("/search")
@login_required
def search():
    q = request.args.get("q", "").strip()
    results = []
    if q:
        results = Material.query.filter(Material.title.ilike(f"%{q}%")).all()
    return render_template("search.html", query=q, results=results)


# ---------------------------------------------------------------------------
# Quiz routes
# ---------------------------------------------------------------------------
@app.route("/subject/<int:subject_id>/quiz", methods=["GET", "POST"])
@login_required
def quiz(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    questions = QuizQuestion.query.filter_by(subject_id=subject_id).all()

    if not questions:
        flash("No quiz is available for this subject yet.", "info")
        return redirect(url_for("subject_detail", subject_id=subject_id))

    if request.method == "POST":
        score = 0
        for question in questions:
            submitted = request.form.get(f"q{question.id}")
            if submitted == question.correct_option:
                score += 1

        result = QuizResult(
            user_id=current_user.id,
            subject_id=subject_id,
            score=score,
            total=len(questions),
        )
        db.session.add(result)
        db.session.commit()

        return render_template(
            "quiz_result.html",
            subject=subject,
            score=score,
            total=len(questions),
        )

    return render_template("quiz.html", subject=subject, questions=questions)


# ---------------------------------------------------------------------------
# Admin routes
# ---------------------------------------------------------------------------
def admin_required(func):
    from functools import wraps

    @wraps(func)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return func(*args, **kwargs)

    return wrapper


@app.route("/admin")
@login_required
@admin_required
def admin_panel():
    subjects = Subject.query.order_by(Subject.name).all()
    materials = Material.query.order_by(Material.upload_date.desc()).all()
    students = User.query.filter_by(role="student").count()
    return render_template("admin.html", subjects=subjects, materials=materials, students=students)


@app.route("/admin/subject/new", methods=["POST"])
@login_required
@admin_required
def new_subject():
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    icon = request.form.get("icon", "📘").strip() or "📘"

    if not name:
        flash("Subject name is required.", "danger")
        return redirect(url_for("admin_panel"))

    if Subject.query.filter_by(name=name).first():
        flash("A subject with that name already exists.", "danger")
        return redirect(url_for("admin_panel"))

    db.session.add(Subject(name=name, description=description, icon=icon))
    db.session.commit()
    flash(f'Subject "{name}" created.', "success")
    return redirect(url_for("admin_panel"))


@app.route("/admin/material/new", methods=["POST"])
@login_required
@admin_required
def new_material():
    subject_id = request.form.get("subject_id")
    title = request.form.get("title", "").strip()
    description = request.form.get("description", "").strip()
    external_link = request.form.get("external_link", "").strip()
    file = request.files.get("file")

    if not subject_id or not title:
        flash("Subject and title are required.", "danger")
        return redirect(url_for("admin_panel"))

    filename = None
    if file and file.filename and allowed_file(file.filename):
        filename = secure_filename(f"{datetime.utcnow().timestamp():.0f}_{file.filename}")
        file.save(os.path.join(app.config["UPLOAD_FOLDER"], filename))
    elif file and file.filename:
        flash("File type not allowed.", "danger")
        return redirect(url_for("admin_panel"))

    material = Material(
        subject_id=subject_id,
        title=title,
        description=description,
        filename=filename,
        external_link=external_link or None,
        uploaded_by=current_user.username,
    )
    db.session.add(material)
    db.session.commit()
    flash(f'Material "{title}" added.', "success")
    return redirect(url_for("admin_panel"))


@app.route("/admin/quiz/new", methods=["POST"])
@login_required
@admin_required
def new_quiz_question():
    subject_id = request.form.get("subject_id")
    question = QuizQuestion(
        subject_id=subject_id,
        question=request.form.get("question", "").strip(),
        option_a=request.form.get("option_a", "").strip(),
        option_b=request.form.get("option_b", "").strip(),
        option_c=request.form.get("option_c", "").strip(),
        option_d=request.form.get("option_d", "").strip(),
        correct_option=request.form.get("correct_option", "a").strip().lower(),
    )
    db.session.add(question)
    db.session.commit()
    flash("Quiz question added.", "success")
    return redirect(url_for("admin_panel"))


@app.route("/admin/material/<int:material_id>/delete")
@login_required
@admin_required
def delete_material(material_id):
    material = Material.query.get_or_404(material_id)
    if material.filename:
        path = os.path.join(app.config["UPLOAD_FOLDER"], material.filename)
        if os.path.exists(path):
            os.remove(path)
    db.session.delete(material)
    db.session.commit()
    flash("Material deleted.", "info")
    return redirect(url_for("admin_panel"))


# ---------------------------------------------------------------------------
# Seed data / CLI helper
# ---------------------------------------------------------------------------
def seed_data():
    if Subject.query.first():
        return  # already seeded

    admin = User(username="admin", email="admin@edubridge.local", role="admin")
    admin.set_password("admin123")
    db.session.add(admin)

    demo = User(username="student", email="student@edubridge.local", role="student")
    demo.set_password("student123")
    db.session.add(demo)

    subjects_data = [
        ("Mathematics", "Algebra, geometry, and problem solving for school students.", "🔢"),
        ("Science", "Physics, chemistry, and biology fundamentals.", "🔬"),
        ("English", "Grammar, comprehension, and writing skills.", "📖"),
        ("Computer Basics", "Introduction to computers and digital literacy.", "💻"),
    ]
    subjects = {}
    for name, desc, icon in subjects_data:
        s = Subject(name=name, description=desc, icon=icon)
        db.session.add(s)
        subjects[name] = s
    db.session.commit()

    materials_data = [
        ("Mathematics", "Basics of Algebra", "Introductory notes covering variables, expressions, and simple equations."),
        ("Mathematics", "Geometry Fundamentals", "Shapes, angles, and area/perimeter formulas explained with examples."),
        ("Science", "Introduction to Physics", "Motion, force, and energy — the building blocks of physics."),
        ("Science", "Human Body Systems", "Overview of the digestive, respiratory, and circulatory systems."),
        ("English", "Grammar Essentials", "Parts of speech, tenses, and common grammar rules."),
        ("Computer Basics", "How Computers Work", "Hardware, software, and the basics of how a computer processes data."),
    ]
    for subj_name, title, desc in materials_data:
        db.session.add(
            Material(
                subject_id=subjects[subj_name].id,
                title=title,
                description=desc,
                uploaded_by="admin",
            )
        )

    quiz_data = [
        ("Mathematics", "What is the value of x in x + 5 = 10?", "3", "5", "10", "15", "b"),
        ("Mathematics", "How many degrees are in a triangle's interior angles?", "90", "180", "270", "360", "b"),
        ("Science", "What force pulls objects toward the Earth?", "Friction", "Tension", "Gravity", "Magnetism", "c"),
        ("Science", "Which organ pumps blood through the body?", "Lungs", "Heart", "Liver", "Kidney", "b"),
        ("English", "Which word is a noun?", "Run", "Quickly", "Table", "Beautiful", "c"),
        ("Computer Basics", "What does CPU stand for?", "Central Process Unit", "Central Processing Unit", "Computer Personal Unit", "Central Processor Utility", "b"),
    ]
    for subj_name, q, a, b, c, d, correct in quiz_data:
        db.session.add(
            QuizQuestion(
                subject_id=subjects[subj_name].id,
                question=q,
                option_a=a,
                option_b=b,
                option_c=c,
                option_d=d,
                correct_option=correct,
            )
        )

    db.session.commit()
    print("Seed data created.")
    print("Admin login   -> username: admin    password: admin123")
    print("Student login -> username: student  password: student123")


@app.cli.command("seed")
def seed_command():
    """Seed the database with demo subjects, materials, and quiz questions."""
    seed_data()


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed_data()
    app.run(debug=True, host="0.0.0.0", port=5000)
