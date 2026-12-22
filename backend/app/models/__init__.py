"""
SQLAlchemy ORM models package.
"""

from app.models.user import User  # noqa: F401  (must register before Interview: FK)
from app.models.interview import Interview
from app.models.message import InterviewMessage
from app.models.code_submission import CodeSubmission
from app.models import catalog  # noqa: F401  (registers canonical dataset tables)
from app.models import coding_round  # noqa: F401  (Stage 3 coding sessions)

__all__ = ["Interview", "InterviewMessage", "CodeSubmission"]
