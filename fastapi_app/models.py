from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.ext.declarative import declarative_base
import datetime

Base = declarative_base()

class Price(Base):
    __tablename__ = "prices"
    id = Column(Integer, primary_key=True, index=True)
    asin = Column(String, index=True)
    url = Column(String)
    title = Column(String)
    price = Column(Float)
    currency = Column(String)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
