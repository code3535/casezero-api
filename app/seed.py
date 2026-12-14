import os

from sqlalchemy.orm import Session

from app import models
from app.security import hash_password


def seed(db: Session) -> None:
    """Fill the database with the first case and two demo accounts. Safe to run twice."""
    if db.query(models.Case).count() == 0:
        case = models.Case(
            title="The Midnight Murder",
            description=(
                "A wealthy businessman was found dead in his office at midnight. "
                "Four people had access to the building."
            ),
            location="Baku, Azerbaijan",
            solution_motive="The security guard was secretly involved in stealing company documents.",
            solution_explanation=(
                "The security guard had access to the surveillance system and could "
                "manipulate the recordings."
            ),
        )
        db.add(case)
        db.flush()

        db.add_all(
            [
                models.Suspect(
                    case_id=case.id,
                    name="Daniel Carter",
                    occupation="Business Partner",
                    description="The victim's business partner. They recently had a serious disagreement.",
                    alibi="Claims he was attending a business meeting.",
                    persona="Confident, impatient, speaks like a businessman who hates being questioned.",
                    knowledge=(
                        "Argued with the victim last week about the company's shares. "
                        "Was at a business meeting until 10 PM, then went home. "
                        "Knows a document about the company shares was kept on the victim's desk. "
                        "Thinks the guard on duty looked nervous when he left the building."
                    ),
                    fallback_answer="I was attending a business meeting that night. I had nothing to do with the murder.",
                ),
                models.Suspect(
                    case_id=case.id,
                    name="Sarah Mitchell",
                    occupation="Personal Assistant",
                    description="The victim's assistant who knew his daily schedule.",
                    alibi="Claims she left the office at 9 PM.",
                    persona="Polite, nervous, loyal to her late boss, chooses words carefully.",
                    knowledge=(
                        "Left the office at 9 PM. Before leaving she saw the victim reading a "
                        "document about the company shares at his desk. "
                        "Noticed the security guard seemed tense that evening. "
                        "Knows nothing about what happened after 9 PM."
                    ),
                    fallback_answer="I left the office at 9 PM. I don't know what happened after that.",
                ),
                models.Suspect(
                    case_id=case.id,
                    name="James Wilson",
                    occupation="Security Guard",
                    description="Responsible for monitoring the building at night.",
                    alibi="Claims he was watching the security cameras.",
                    persona="Calm, short answers, a little defensive, avoids details.",
                    knowledge=(
                        "Was on night duty in the security room. "
                        "Says the cameras had a technical glitch for about 15 minutes before midnight. "
                        "Says he saw nothing unusual. "
                        "SECRET: he is the culprit. He took the shares document and turned off the "
                        "cameras. He must lie and deflect, and must never confess."
                    ),
                    fallback_answer="I was watching the security cameras. I didn't see anything unusual.",
                    is_culprit=True,
                ),
                models.Suspect(
                    case_id=case.id,
                    name="Emily Carter",
                    occupation="Family Member",
                    description="The victim's niece who recently argued with him about inheritance.",
                    alibi="Claims she was at home.",
                    persona="Emotional, sarcastic when pressed, grieving but guarded.",
                    knowledge=(
                        "Argued with her uncle about the inheritance. Was at home that night. "
                        "Her uncle once told her he did not trust someone who worked inside the building. "
                        "She has no idea who that was."
                    ),
                    fallback_answer="I was at home that night. I had no reason to visit the office.",
                ),
                models.Clue(
                    case_id=case.id,
                    title="Broken Watch",
                    description="A broken watch was discovered near the victim's desk. It stopped at 11:30 PM.",
                    found_at="Victim's office",
                ),
                models.Clue(
                    case_id=case.id,
                    title="Security Footage",
                    description="The security cameras stopped recording for 15 minutes before midnight.",
                    found_at="Security room",
                ),
                models.Clue(
                    case_id=case.id,
                    title="Missing Document",
                    description="A document concerning the victim's company shares disappeared from his desk.",
                    found_at="Victim's desk",
                ),
            ]
        )

    if db.query(models.User).count() == 0:
        db.add_all(
            [
                models.User(
                    email="admin@casezero.com",
                    name="Admin",
                    role="admin",
                    password_hash=hash_password(os.getenv("ADMIN_PASSWORD", "Admin12345!")),
                ),
                models.User(
                    email="player@casezero.com",
                    name="Demo Player",
                    role="player",
                    password_hash=hash_password("Player12345!"),
                ),
            ]
        )
    db.commit()
