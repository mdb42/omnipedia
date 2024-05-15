from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.orm import relationship
from . import db
from datetime import datetime

class Persona(db.Model):
    __tablename__ = 'personas'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    configuration_prompt = Column(Text)
    chat_link = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)
    interactions = relationship("Interaction", back_populates="persona")
    contributions = relationship("Contribution", back_populates="persona")
    configurations = relationship("Configuration", back_populates="persona")
