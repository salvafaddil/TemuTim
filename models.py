import enum
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db, login_manager

# ---------- Fixed choices (tuples: they never change while the app runs) ----------
# Proposed values: edit them together as a team.
CATEGORIES = (
    "Technology",
    "Business",
    "Health",
    "Science",
    "Design and Art",
    "Social and Law",
    "Other",
)
# UI faculty acronyms. Edit together as a team. Vokasi and Pascasarjana are added for completeness.
FACULTIES = (
    "FK",        # Kedokteran
    "FKG",       # Kedokteran Gigi
    "FMIPA",     # Matematika dan Ilmu Pengetahuan Alam
    "FT",        # Teknik
    "FH",        # Hukum
    "FEB",       # Ekonomi dan Bisnis
    "FIB",       # Ilmu Pengetahuan Budaya
    "FPsi",      # Psikologi
    "FISIP",     # Ilmu Sosial dan Ilmu Politik
    "FKM",       # Kesehatan Masyarakat
    "Fasilkom",  # Ilmu Komputer
    "FIK",       # Ilmu Keperawatan
    "FF",        # Farmasi
    "FIA",       # Ilmu Administrasi
    "Vokasi",
    "Pascasarjana",
)


# Enums for the two status fields (see docs/database-design.md).
# Use them like this: post.status = PostStatus.closed, request.status == RequestStatus.accepted
# In templates, show the text with post.status.value.
class PostStatus(enum.Enum):
    open = "open"
    closed = "closed"


class RequestStatus(enum.Enum):
    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"


def now():
    return datetime.now(timezone.utc)


# ---------- Link tables (many-to-many) ----------
user_skill = db.Table(
    "user_skill",
    db.Column("user_id", db.Integer, db.ForeignKey("user.id"), primary_key=True),
    db.Column("skill_id", db.Integer, db.ForeignKey("skill.id"), primary_key=True),
)

post_skill = db.Table(
    "post_skill",
    db.Column("post_id", db.Integer, db.ForeignKey("team_post.id"), primary_key=True),
    db.Column("skill_id", db.Integer, db.ForeignKey("skill.id"), primary_key=True),
)


# ---------- Tables (each class = one table, each object = one row) ----------
class User(UserMixin, db.Model):
    # Register only collects name, email, and password, so the profile columns below
    # stay empty (nullable) until the student fills them in. The Edit Profile form
    # (routes_profile.py) is what makes faculty, study program, class year, and contact required.
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    faculty = db.Column(db.String(100))
    study_program = db.Column(db.String(100))
    class_year = db.Column(db.Integer)
    bio = db.Column(db.Text)
    contact = db.Column(db.String(100))
    competition_experience = db.Column(db.Text)

    skills = db.relationship("Skill", secondary=user_skill, backref="users")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Skill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)


class TeamPost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    competition_name = db.Column(db.String(150), nullable=False)
    organizer = db.Column(db.String(150))
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    info_link = db.Column(db.String(300))
    deadline = db.Column(db.Date, nullable=False)
    slots_needed = db.Column(db.Integer, nullable=False, default=1)
    wanted_faculties = db.Column(db.String(300))  # simple text, e.g. "Teknik, Kedokteran"
    status = db.Column(db.Enum(PostStatus), nullable=False, default=PostStatus.open)
    created_at = db.Column(db.DateTime, nullable=False, default=now)

    owner = db.relationship("User", backref="posts")
    wanted_skills = db.relationship("Skill", secondary=post_skill, backref="posts")

    def accepted_requests(self):
        return [r for r in self.requests if r.status == RequestStatus.accepted]

    def slots_left(self):
        return self.slots_needed - len(self.accepted_requests())

    def team_members(self):
        # The team is the owner plus everyone whose request was accepted.
        return [self.owner] + [r.applicant for r in self.accepted_requests()]

    def close_if_full(self):
        # Call this after accepting a request. The caller commits the session.
        if self.slots_left() <= 0:
            self.status = PostStatus.closed


class JoinRequest(db.Model):
    # One request per student per post.
    __table_args__ = (
        db.UniqueConstraint("post_id", "applicant_id", name="one_request_per_post"),
    )

    id = db.Column(db.Integer, primary_key=True)
    post_id = db.Column(db.Integer, db.ForeignKey("team_post.id"), nullable=False)
    applicant_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum(RequestStatus), nullable=False, default=RequestStatus.pending)
    created_at = db.Column(db.DateTime, nullable=False, default=now)

    post = db.relationship("TeamPost", backref="requests")
    applicant = db.relationship("User", backref="join_requests")


# Tells Flask-Login how to find the logged-in user from the id kept in the session.
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
