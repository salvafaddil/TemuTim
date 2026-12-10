
from datetime import date
from urllib.parse import urlparse

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from extensions import db
from models import TeamPost, Skill, PostStatus, CATEGORIES, FACULTIES


bp = Blueprint("posts", __name__, url_prefix="/posts")


# ==================================================
# 1. BROWSE AND FILTER POSTS
# ==================================================

@bp.route("/")
@login_required
def browse_posts():
    keyword = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    faculty = request.args.get("faculty", "").strip()
    skill_id = request.args.get("skill", "").strip()
    upcoming = request.args.get("upcoming") == "1"

    query = TeamPost.query.filter_by(status=PostStatus.open)

    # Keyword filter
    if keyword:
        search = f"%{keyword}%"
        query = query.filter(
            db.or_(
                TeamPost.competition_name.ilike(search),
                TeamPost.organizer.ilike(search),
                TeamPost.description.ilike(search),
            )
        )

    # Category filter
    if category in CATEGORIES:
        query = query.filter(TeamPost.category == category)

    # Faculty filter
    if faculty in FACULTIES:
        query = query.filter(
            db.or_(
                TeamPost.wanted_faculties.is_(None),
                TeamPost.wanted_faculties == "",
                TeamPost.wanted_faculties == faculty,
                TeamPost.wanted_faculties.like(f"{faculty},%"),
                TeamPost.wanted_faculties.like(f"%, {faculty},%"),
                TeamPost.wanted_faculties.like(f"%, {faculty}"),
            )
        )

    # Skill filter
    if skill_id.isdigit():
        query = query.filter(
            TeamPost.wanted_skills.any(Skill.id == int(skill_id))
        )
    else:
        skill_id = ""

    # Upcoming deadline filter
    if upcoming:
        query = query.filter(TeamPost.deadline >= date.today())

    posts = query.order_by(TeamPost.created_at.desc()).all()
    skills = Skill.query.order_by(Skill.name.asc()).all()

    return render_template(
        "posts/browse.html",
        posts=posts,
        skills=skills,
        categories=CATEGORIES,
        faculties=FACULTIES,
        keyword=keyword,
        selected_category=category,
        selected_faculty=faculty,
        selected_skill=skill_id,
        upcoming=upcoming,
        today=date.today(),
    )


# ==================================================
# 2. POST DETAIL
# ==================================================

@bp.route("/<int:post_id>")
@login_required
def post_detail(post_id):
    post = db.get_or_404(TeamPost, post_id)

    return render_template(
        "posts/detail.html",
        post=post
    )


# ==================================================
# 3. CREATE POST
# ==================================================

@bp.route("/new", methods=["GET", "POST"])
@login_required
def create_post():

    if request.method == "POST":
        competition_name = request.form.get("competition_name", "").strip()
        organizer = request.form.get("organizer", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        info_link = request.form.get("info_link", "").strip()
        deadline_input = request.form.get("deadline", "").strip()
        slots_input = request.form.get("slots_needed", "").strip()

        selected_skill_ids = request.form.getlist("wanted_skills")
        selected_faculties = request.form.getlist("wanted_faculties")

        errors = []

        if not competition_name or not category or not description:
            errors.append("Please fill in all required fields.")

        if category not in CATEGORIES:
            errors.append("Please select a valid category.")

        try:
            deadline = date.fromisoformat(deadline_input)
        except ValueError:
            deadline = None
            errors.append("Please enter a valid deadline.")

        try:
            slots_needed = int(slots_input)
            if slots_needed < 1:
                errors.append("Members needed must be at least 1.")
        except ValueError:
            slots_needed = 0
            errors.append("Please enter a valid number of members.")

        if info_link:
            parsed_link = urlparse(info_link)
            if parsed_link.scheme not in ("http", "https") or not parsed_link.netloc:
                errors.append("Please enter a valid URL.")

        valid_skill_ids = all(item.isdigit() for item in selected_skill_ids)
        selected_skills = []

        if valid_skill_ids:
            skill_ids = list(set(map(int, selected_skill_ids)))
            selected_skills = Skill.query.filter(
                Skill.id.in_(skill_ids)
            ).all()

            if len(selected_skills) != len(skill_ids):
                errors.append("Please select valid skills.")
        else:
            errors.append("Please select valid skills.")

        if not all(item in FACULTIES for item in selected_faculties):
            errors.append("Please select valid faculties.")

        if errors:
            for error in errors:
                flash(error, "danger")

        else:
            new_post = TeamPost(
                owner_id=current_user.id,
                competition_name=competition_name,
                organizer=organizer or None,
                category=category,
                description=description,
                info_link=info_link or None,
                deadline=deadline,
                slots_needed=slots_needed,
                wanted_faculties=", ".join(selected_faculties) or None,
                status=PostStatus.open,
                wanted_skills=selected_skills,
            )

            db.session.add(new_post)
            db.session.commit()

            flash("Your team post has been created successfully!", "success")

            return redirect(
                url_for("posts.post_detail", post_id=new_post.id)
            )

    skills = Skill.query.order_by(Skill.name.asc()).all()

    return render_template(
        "posts/create.html",
        categories=CATEGORIES,
        faculties=FACULTIES,
        skills=skills,
    )


# ==================================================
# 4. EDIT POST
# ==================================================

@bp.route("/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = db.get_or_404(TeamPost, post_id)

    # Only the post owner can edit
    if post.owner_id != current_user.id:
        flash("You are not allowed to edit this post.", "danger")
        return redirect(url_for("posts.post_detail", post_id=post.id))

    skills = Skill.query.order_by(Skill.name.asc()).all()

    if request.method == "POST":
        competition_name = request.form.get("competition_name", "").strip()
        organizer = request.form.get("organizer", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        info_link = request.form.get("info_link", "").strip()
        deadline_input = request.form.get("deadline", "").strip()
        slots_input = request.form.get("slots_needed", "").strip()

        selected_skill_ids = request.form.getlist("wanted_skills")
        selected_faculties = request.form.getlist("wanted_faculties")

        errors = []

        if not competition_name or not category or not description:
            errors.append("Please fill in all required fields.")

        if category not in CATEGORIES:
            errors.append("Please select a valid category.")

        try:
            deadline = date.fromisoformat(deadline_input)
        except ValueError:
            deadline = None
            errors.append("Please enter a valid deadline.")

        try:
            slots_needed = int(slots_input)
            if slots_needed < 1:
                errors.append("Members needed must be at least 1.")
            elif slots_needed < len(post.accepted_requests()):
                errors.append(
                    "Members needed cannot be less than the number of accepted members."
                )
        except ValueError:
            slots_needed = 0
            errors.append("Please enter a valid number of members.")

        if info_link:
            parsed_link = urlparse(info_link)
            if parsed_link.scheme not in ("http", "https") or not parsed_link.netloc:
                errors.append("Please enter a valid URL.")

        valid_skill_ids = all(item.isdigit() for item in selected_skill_ids)
        selected_skills = []

        if valid_skill_ids:
            skill_ids = list(set(map(int, selected_skill_ids)))
            selected_skills = Skill.query.filter(
                Skill.id.in_(skill_ids)
            ).all()

            if len(selected_skills) != len(skill_ids):
                errors.append("Please select valid skills.")
        else:
            errors.append("Please select valid skills.")

        if not all(item in FACULTIES for item in selected_faculties):
            errors.append("Please select valid faculties.")

        if errors:
            for error in errors:
                flash(error, "danger")

        else:
            post.competition_name = competition_name
            post.organizer = organizer or None
            post.category = category
            post.description = description
            post.info_link = info_link or None
            post.deadline = deadline
            post.slots_needed = slots_needed
            post.wanted_faculties = ", ".join(selected_faculties) or None
            post.wanted_skills = selected_skills

            db.session.commit()

            flash("Your team post has been updated successfully!", "success")

            return redirect(
                url_for("posts.post_detail", post_id=post.id)
            )

    return render_template(
        "posts/edit.html",
        post=post,
        categories=CATEGORIES,
        faculties=FACULTIES,
        skills=skills,
    )


# ==================================================
# 5. CLOSE POST
# ==================================================

@bp.route("/<int:post_id>/close", methods=["POST"])
@login_required
def close_post(post_id):
    post = db.get_or_404(TeamPost, post_id)

    # Only the post owner can close
    if post.owner_id != current_user.id:
        flash("You are not allowed to close this post.", "danger")
        return redirect(url_for("posts.post_detail", post_id=post.id))

    if post.status == PostStatus.closed:
        flash("This post is already closed.", "warning")
    else:
        post.status = PostStatus.closed
        db.session.commit()
        flash("Your team post has been closed successfully!", "success")

    return redirect(url_for("posts.post_detail", post_id=post.id))
