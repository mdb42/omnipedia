# app/auth/models.py

from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.extensions import db, logger

class Profile(db.Model):
    __tablename__ = 'profile'
    
    # Identification Fields
    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(36), unique=True, nullable=False, index=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    
    # Profile Fields
    profile_image_url = db.Column(db.String(255), nullable=True)  # URL to a profile image
    language = db.Column(db.String(50), default='English')  # User's preferred language

    # Preferences Fields
    email_notifications = db.Column(db.Boolean, default=True)  # User preference for email notifications
    dark_mode = db.Column(db.Boolean, default=False)  # User preference for dark mode
    
    # Audit Fields
    created_at = db.Column(db.DateTime, default=datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc), nullable=False)
    
    def __repr__(self):
        return f'<Profile {self.username}>'
