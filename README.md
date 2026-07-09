# EduBridge — Free Study Resource & Learning Platform

**SDG Focus:** SDG 4 — Quality Education

## 1. Selected SDG and Reason for Selection

I selected **SDG 4: Quality Education**, which aims to ensure inclusive and equitable
access to learning for everyone. Many students, especially in under-resourced or rural
areas, don't have consistent access to structured study materials, tutors, or a way to
check their own understanding of a topic. This directly affects academic outcomes and
long-term opportunity, which is why I chose to build for it.

## 2. Problem Statement

- **What is the problem?** Students without access to paid coaching, tutors, or a
  reliable internet library often rely on scattered, unorganized material (random PDFs,
  social media posts, incomplete notes) with no way to verify whether they've actually
  understood a topic.
- **Where does this problem exist?** Most acutely in rural schools and low-income
  households, but it applies broadly to any self-learner without a private tutor.
- **Who is affected?** School and early college students, and informal learners who
  can't afford supplementary coaching.
- **Why is it serious?** Gaps in foundational subjects compound over time; a student who
  falls behind in Class 8 math struggles disproportionately by Class 10.
- **What happens if it's not solved?** Widening the education gap between students with
  private support and those without, reducing future opportunities for the latter group.

## 3. Proposed Solution

**EduBridge** is a web application that gives every student a single, free, organized
place to find study materials by subject, test their understanding with short quizzes,
and track their own completion progress.

- **How the system works:** An admin (e.g. a teacher or the platform maintainer) uploads
  notes/resources and quiz questions per subject. Students register for free, browse by
  subject, download/view materials, mark them complete, and take quizzes for instant
  feedback and a score.
- **How it helps solve the problem:** It centralizes free, structured resources and adds
  a self-check mechanism (quizzes) so students get feedback without needing a tutor.
- **Who uses it:** Students (primary users) and admins/teachers (who curate content).

## 4. Project Features

1. **User registration & login** — separate student and admin roles with secure,
   hashed passwords (Flask-Login + Werkzeug).
2. **Subject browsing** — materials organized into subjects (Math, Science, English,
   Computer Basics, etc.), each with an icon and description.
3. **Material upload & download** — admins upload PDFs/docs/images or add external
   links; students can view or download them directly.
4. **Progress tracking** — students mark materials as completed and see a completion
   percentage on their dashboard.
5. **Subject quizzes** — multiple-choice quizzes per subject with instant scoring and
   feedback; results are saved and shown in "recent quiz results."
6. **Search** — students can search materials by title across all subjects.
7. **Admin panel** — add subjects, upload materials, add quiz questions, and delete
   materials, all from one dashboard.

## 5. Technology Stack

- **Backend:** Python 3, Flask
- **Database/ORM:** SQLite via Flask-SQLAlchemy
- **Auth:** Flask-Login, Werkzeug password hashing
- **Frontend:** Jinja2 templates, Bootstrap 5, custom CSS
- **File storage:** local filesystem (`static/uploads/`)

## 6. Project Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Initialize and seed the database (creates demo accounts + sample content)
python3 -c "from app import app, db, seed_data; app.app_context().push(); db.create_all(); seed_data()"

# 3. Run the app
python3 app.py
```

The app runs at `http://localhost:5000`.

**Demo accounts (created by the seed step):**
| Role    | Username | Password   |
|---------|----------|------------|
| Admin   | admin    | admin123   |
| Student | student  | student123 |

## 7. Project Screenshots

_Add screenshots here before submission: homepage, dashboard, subject page, quiz page,
quiz result, and admin panel — covering registration, browsing, taking a quiz, and
admin content upload._

## 8. Open Source Repository

_Push this project to GitHub and paste the repository link here before submission._

## 9. Future Scope

- Add discussion forums/comments per material so students can ask questions.
- Support video content and embedded video lessons, not just documents.
- Add difficulty levels and adaptive quizzes based on past performance.
- Offline/PWA support for low-connectivity areas.
- Teacher analytics dashboard showing class-wide progress and weak topics.
- Multi-language support for regional-language learners.
