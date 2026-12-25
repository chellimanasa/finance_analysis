import os
from dotenv import load_dotenv
from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    Date,
    DateTime,
    Float,
    Boolean,
    JSON,
    ForeignKey,
    create_engine,
    Index,
    event,
)
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timezone

load_dotenv()
engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///./expenses.db"))
if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def enable_fk(conn, _):
        conn.execute("PRAGMA foreign_keys=ON")


Session = sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()


def now():
    return datetime.now(timezone.utc)


def pk():
    return Column(Integer, primary_key=True)


def owner():
    return Column(Integer, ForeignKey("users.id"), nullable=False, index=True)


class User(Base):
    __tablename__ = "users"
    id = pk()
    name = Column(String(80), nullable=False)
    email = Column(String(254), unique=True, nullable=False)
    password_hash = Column(String, nullable=False)


class Tx(Base):
    __tablename__ = "transactions"
    id = pk()
    user_id = owner()
    date = Column(Date, nullable=False)
    amount = Column(Numeric(14, 2), nullable=False)
    category = Column(String(60), nullable=False)
    merchant = Column(String(120), nullable=False)
    payment = Column(String(50), nullable=False)
    location = Column(String(100))
    __table_args__ = (
        Index("ix_history", "user_id", "date", "id"),
        {"sqlite_autoincrement": True},
    )


class Profile(Base):
    __tablename__ = "spending_profiles"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    data = Column(JSON, nullable=False)


class Result(Base):
    __tablename__ = "anomaly_results"
    transaction_id = Column(
        Integer, ForeignKey("transactions.id", ondelete="CASCADE"), primary_key=True
    )
    score = Column(Float, nullable=False)
    unusual = Column(Boolean, nullable=False)
    model = Column(String, nullable=False)
    detected = Column(DateTime(timezone=True), default=now)


class Explanation(Base):
    __tablename__ = "anomaly_explanations"
    transaction_id = Column(
        Integer, ForeignKey("transactions.id", ondelete="CASCADE"), primary_key=True
    )
    data = Column(JSON, nullable=False)


class Feedback(Base):
    __tablename__ = "user_feedback"
    id = pk()
    user_id = owner()
    transaction_id = Column(
        Integer, ForeignKey("transactions.id", ondelete="CASCADE"), index=True
    )
    verdict = Column(String, nullable=False)
    created = Column(DateTime(timezone=True), default=now)


class Evaluation(Base):
    __tablename__ = "model_evaluation"
    id = pk()
    data = Column(JSON, nullable=False)
    created = Column(DateTime(timezone=True), default=now)


def db():
    with Session() as session:
        yield session


def init():
    Base.metadata.create_all(engine)


if __name__ == "__main__":
    init()
