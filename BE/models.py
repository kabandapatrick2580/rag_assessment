"""
SQLAlchemy ORM models.

Two tables:
  * documents            -> metadata for every ingested PDF
  * unanswered_questions -> questions the RAG pipeline could not ground,
                            kept for admin review.
"""

from datetime import datetime, timezone

from database import db


def _utcnow() -> datetime:
    """Timezone-aware UTC now (avoids the deprecated datetime.utcnow)."""
    return datetime.now(timezone.utc)


# Document lifecycle states.
DOC_STATUS_INDEXED = "indexed"
DOC_STATUS_REMOVED = "removed"

# Unanswered question lifecycle states.
Q_STATUS_PENDING = "pending"
Q_STATUS_RESOLVED = "resolved"
Q_STATUS_IGNORED = "ignored"


class Document(db.Model):
    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    # Original filename, used as the public identifier in the API.
    document_name = db.Column(db.String(512), nullable=False, unique=True, index=True)
    file_path = db.Column(db.String(1024), nullable=False)
    total_pages = db.Column(db.Integer, default=0)
    total_chunks = db.Column(db.Integer, default=0)
    uploaded_at = db.Column(db.DateTime, default=_utcnow)
    # "indexed" or "removed".
    status = db.Column(db.String(32), default=DOC_STATUS_INDEXED, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "document_name": self.document_name,
            "file_path": self.file_path,
            "total_pages": self.total_pages,
            "total_chunks": self.total_chunks,
            "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None,
            "status": self.status,
        }


class UnansweredQuestion(db.Model):
    __tablename__ = "unanswered_questions"

    id = db.Column(db.Integer, primary_key=True)
    question = db.Column(db.Text, nullable=False)
    # The grounded-fallback answer we returned to the user.
    attempted_answer = db.Column(db.Text)
    # Short, human-readable summary of whatever weak context we did retrieve.
    retrieved_context_summary = db.Column(db.Text)
    # Best cosine similarity seen for this question (0..1). Helps the admin judge
    # how close we were.
    similarity_score = db.Column(db.Float, default=0.0)
    # "pending" | "resolved" | "ignored"
    status = db.Column(db.String(32), default=Q_STATUS_PENDING, index=True)
    created_at = db.Column(db.DateTime, default=_utcnow)
    resolved_at = db.Column(db.DateTime, nullable=True)
    resolved_by_document_name = db.Column(db.String(512), nullable=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "question": self.question,
            "attempted_answer": self.attempted_answer,
            "retrieved_context_summary": self.retrieved_context_summary,
            "similarity_score": self.similarity_score,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "resolved_by_document_name": self.resolved_by_document_name,
        }
