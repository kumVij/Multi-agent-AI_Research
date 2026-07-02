from sqlalchemy import create_engine, Column, String, Text, DateTime, func
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from contextlib import contextmanager
from config.settings import settings

Base = declarative_base()

class Report(Base):
    __tablename__ = "reports"

    id = Column(String, primary_key=True)
    session_id = Column(String, index=True)
    topic = Column(String)
    user_id = Column(String, nullable=True)
    final_report = Column(Text)
    status = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    execution_time_seconds = Column(String, nullable=True)

engine = create_engine(settings.database_url)
Base.metadata.create_all(engine)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

@contextmanager
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def save_report(session_id: str, topic: str, report: str,
                user_id: str = None, execution_time: str = None):
    with get_db() as db:
        record = Report(
            id=session_id,
            session_id=session_id,
            topic=topic,
            user_id=user_id,
            final_report=report,
            status="complete",
            execution_time_seconds=str(execution_time) if execution_time is not None else None
        )
        db.add(record)
        db.commit()

def get_reports(limit: int = 20) -> list:
    with get_db() as db:
        results = db.query(Report).order_by(
            Report.created_at.desc()
        ).limit(limit).all()
        for r in results:
            db.expunge(r)
        return results

def get_report_by_session(session_id: str) -> Report:
    with get_db() as db:
        report = db.query(Report).filter(Report.session_id == session_id).first()
        if report:
            db.expunge(report)
        return report

def get_reports_by_user(user_id: str, limit: int = 20) -> list:
    with get_db() as db:
        results = db.query(Report).filter(Report.user_id == user_id).order_by(
            Report.created_at.desc()
        ).limit(limit).all()
        for r in results:
            db.expunge(r)
        return results

def get_report_count() -> int:
    with get_db() as db:
        return db.query(func.count(Report.id)).scalar()