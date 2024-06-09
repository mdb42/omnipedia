# app/auth/models.py

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Table
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

db = SQLAlchemy()

# Association table for Role-Permission Many-to-Many relationship
role_permission = db.Table(
    'role_permission',
    db.Column('role_id', db.Integer, db.ForeignKey('role.id'), primary_key=True),
    db.Column('permission_id', db.Integer, db.ForeignKey('permission.id'), primary_key=True)
)

# Association table for Account-Role Many-to-Many relationship
account_role = db.Table(
    'account_role',
    db.Column('account_id', db.Integer, db.ForeignKey('account.id'), primary_key=True),
    db.Column('role_id', db.Integer, db.ForeignKey('role.id'), primary_key=True)
)

class Role(db.Model):
    __tablename__ = 'role'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    permissions = db.relationship("Permission", secondary=role_permission, back_populates="roles")
    accounts = db.relationship("Account", secondary=account_role, back_populates="roles")

class Permission(db.Model):
    __tablename__ = 'permission'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    roles = db.relationship("Role", secondary=role_permission, back_populates="permissions")

class Account(db.Model):
    __tablename__ = 'account'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    hashed_password = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(100), nullable=True)
    registration_date = db.Column(db.DateTime, default=datetime.now(timezone.utc))
    last_login = db.Column(db.DateTime)
    last_activity = db.Column(db.DateTime, onupdate=datetime.now(timezone.utc))
    status = db.Column(db.String(50), default='active', nullable=False)
    profile_image_url = db.Column(db.String(255), nullable=True)  # URL to a profile image
    bio = db.Column(db.String(1000), nullable=True)  # Short biography or description
    time_zone = db.Column(db.String(50), nullable=True)  # User's preferred time zone
    language = db.Column(db.String(50), default='English')  # User's preferred language
    roles = db.relationship("Role", secondary=account_role, back_populates="accounts")