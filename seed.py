
from datetime import date, timedelta

from app import app
from extensions import db
from models import (
    User,
    Skill,
    TeamPost,
    PostStatus,
)


def seed_skills():
    """Add sample skills to the database."""

    skill_names = [
        "Python",
        "UI/UX Design",
        "Data Analysis",
        "Graphic Design",
        "Business Development",
        "Machine Learning",
        "Web Development",
        "Public Speaking",
    ]

    skills = {}

    for name in skill_names:
        skill = Skill.query.filter_by(name=name).first()

        if skill is None:
            skill = Skill(name=name)
            db.session.add(skill)

        skills[name] = skill

    db.session.flush()

    return skills


def seed_users(skills):
    """Add sample student accounts."""

    sample_users = [
        {
            "name": "Nadia Putri",
            "email": "nadia.demo@ui.ac.id",
            "faculty": "Fasilkom",
            "study_program": "Sistem Informasi",
            "class_year": 2025,
            "bio": "Interested in UI/UX and product design.",
            "contact": "081200000001",
            "competition_experience": "UI Design Competition",
            "skills": ["UI/UX Design", "Graphic Design"],
        },
        {
            "name": "Bima Pratama",
            "email": "bima.demo@ui.ac.id",
            "faculty": "FT",
            "study_program": "Teknik Komputer",
            "class_year": 2024,
            "bio": "Interested in technology and AI.",
            "contact": "081200000002",
            "competition_experience": "Technology Innovation Challenge",
            "skills": ["Python", "Machine Learning", "Web Development"],
        },
        {
            "name": "Alya Maharani",
            "email": "alya.demo@ui.ac.id",
            "faculty": "FEB",
            "study_program": "Manajemen",
            "class_year": 2025,
            "bio": "Interested in business and entrepreneurship.",
            "contact": "081200000003",
            "competition_experience": "Business Plan Competition",
            "skills": ["Business Development", "Data Analysis", "Public Speaking"],
        },
    ]

    users = {}

    for data in sample_users:
        user = User.query.filter_by(email=data["email"]).first()

        if user is None:
            user = User(
                name=data["name"],
                email=data["email"],
                faculty=data["faculty"],
                study_program=data["study_program"],
                class_year=data["class_year"],
                bio=data["bio"],
                contact=data["contact"],
                competition_experience=data["competition_experience"],
            )

            user.set_password("demo12345")
            db.session.add(user)

        user.skills = [skills[name] for name in data["skills"]]
        users[data["email"]] = user

    db.session.flush()

    return users


def seed_posts(users, skills):
    """Add sample team posts."""

    sample_posts = [
        {
            "owner_email": "nadia.demo@ui.ac.id",
            "competition_name": "UI/UX Design Challenge 2026",
            "organizer": "Design Innovation Community",
            "category": "Design and Art",
            "description": (
                "Looking for teammates to create an innovative "
                "digital product. We need people interested in "
                "design and visual communication."
            ),
            "info_link": "https://example.com/uiux-challenge",
            "deadline": date.today() + timedelta(days=30),
            "slots_needed": 3,
            "wanted_faculties": "Fasilkom, FIB",
            "wanted_skills": ["UI/UX Design", "Graphic Design"],
        },
        {
            "owner_email": "alya.demo@ui.ac.id",
            "competition_name": "National Business Plan Competition",
            "organizer": "Student Business Association",
            "category": "Business",
            "description": (
                "Looking for teammates to develop a sustainable "
                "business idea and prepare a business plan."
            ),
            "info_link": "https://example.com/business-plan",
            "deadline": date.today() + timedelta(days=45),
            "slots_needed": 2,
            "wanted_faculties": "FEB, Fasilkom",
            "wanted_skills": ["Business Development", "Data Analysis"],
        },
        {
            "owner_email": "bima.demo@ui.ac.id",
            "competition_name": "AI Innovation Challenge 2026",
            "organizer": "Technology Research Community",
            "category": "Technology",
            "description": (
                "Looking for teammates to develop an AI-based "
                "solution for a real-world problem."
            ),
            "info_link": "https://example.com/ai-challenge",
            "deadline": date.today() + timedelta(days=60),
            "slots_needed": 3,
            "wanted_faculties": "Fasilkom, FMIPA, FT",
            "wanted_skills": ["Python", "Machine Learning"],
        },
    ]

    for data in sample_posts:
        owner = users[data["owner_email"]]

        existing_post = TeamPost.query.filter_by(
            owner_id=owner.id,
            competition_name=data["competition_name"],
        ).first()

        if existing_post is not None:
            continue

        post = TeamPost(
            owner=owner,
            competition_name=data["competition_name"],
            organizer=data["organizer"],
            category=data["category"],
            description=data["description"],
            info_link=data["info_link"],
            deadline=data["deadline"],
            slots_needed=data["slots_needed"],
            wanted_faculties=data["wanted_faculties"],
            status=PostStatus.open,
        )

        post.wanted_skills = [
            skills[name] for name in data["wanted_skills"]
        ]

        db.session.add(post)


def seed_database():
    """Populate the database with sample data."""

    with app.app_context():
        try:
            skills = seed_skills()
            users = seed_users(skills)
            seed_posts(users, skills)

            db.session.commit()

            print("Sample data successfully added!")
            print(f"Total skills: {Skill.query.count()}")
            print(f"Total users: {User.query.count()}")
            print(f"Total team posts: {TeamPost.query.count()}")

        except Exception as error:
            db.session.rollback()
            print(f"Failed to add sample data: {error}")
            raise


if __name__ == "__main__":
    seed_database()
