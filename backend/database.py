from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./pricing.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Settings(Base):
    __tablename__ = "settings"
    id = Column(Integer, primary_key=True, index=True)
    threshold = Column(Integer, default=50)
    max_price_percent = Column(Float, default=50.0)  # e.g. max 50% increase allowed
    review_frequency = Column(String, default="daily")  # hourly/daily/weekly/monthly
    ai_prompt = Column(String, default="")


class PriceHistory(Base):
    __tablename__ = "price_history"
    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(String)
    variant_id = Column(String)
    product_title = Column(String)
    old_price = Column(Float)
    new_price = Column(Float)
    inventory = Column(Integer)
    ai_reason = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()