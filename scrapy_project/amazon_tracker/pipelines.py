import os
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, MetaData, Table
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import json

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///../data/prices.db')

from sqlalchemy.ext.declarative import declarative_base
Base = declarative_base()

class Price(Base):
    __tablename__ = 'prices'
    id = Column(Integer, primary_key=True)
    asin = Column(String, index=True)
    url = Column(String)
    title = Column(String)
    price = Column(Float)
    currency = Column(String)
    timestamp = Column(String)  # store iso str

class SQLitePipeline:
    def __init__(self):
        self.engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def process_item(self, item, spider):
        session = self.Session()
        price = Price(
            asin=item.get('asin'),
            url=item.get('url'),
            title=item.get('title'),
            price=item.get('price'),
            currency=item.get('currency'),
            timestamp=item.get('timestamp') or datetime.utcnow().isoformat()
        )
        session.add(price)
        session.commit()
        session.close()
        return item
