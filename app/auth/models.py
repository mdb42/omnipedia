# app/auth/models.py

from sqlalchemy.orm import relationship
from flask_login import UserMixin
from datetime import datetime, timezone
from app.extensions import db, logger
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import text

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
    permissions = db.relationship("Permission", secondary=role_permission, back_populates="roles", cascade="all, delete")
    accounts = db.relationship("Account", secondary=account_role, back_populates="roles")

class Permission(db.Model):
    __tablename__ = 'permission'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    roles = db.relationship("Role", secondary=role_permission, back_populates="permissions")

class Account(db.Model, UserMixin):
    __tablename__ = 'account'
    
    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(36), unique=True, nullable=False, index=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    hashed_password = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(320), unique=True, nullable=False, index=True)
    roles = db.relationship("Role", secondary=account_role, back_populates="accounts")

    activation_token = db.Column(db.String(255), nullable=True)
    confirmed = db.Column(db.Boolean, default=False, index=True)
    confirmed_at = db.Column(db.DateTime, nullable=True)
    agreed_tos_at = db.Column(db.DateTime, nullable=True)

    last_login_at = db.Column(db.DateTime, index=True)
    last_login_ip = db.Column(db.String(45), nullable=True)
    current_login_at = db.Column(db.DateTime, index=True)
    current_login_ip = db.Column(db.String(45), nullable=True)
    
    reset_password_token = db.Column(db.String(100), nullable=True)
    reset_password_sent_at = db.Column(db.DateTime, nullable=True)
    failed_login_attempts = db.Column(db.Integer, default=0)
    account_locked = db.Column(db.Boolean, default=False, index=True)
    account_locked_at = db.Column(db.DateTime, nullable=True)
    account_locked_until = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, server_default=text('CURRENT_TIMESTAMP'), nullable=False)
    updated_at = db.Column(db.DateTime, server_default=text('CURRENT_TIMESTAMP'), onupdate=datetime.now, nullable=False)
    
    def __repr__(self):
        return f'<Account {self.username}>'
    
    def get_id(self):
        return self.id
    
    def get_roles(self):
        return self.roles
    
    def has_role(self, role_name):
        try:
            return any(role.name == role_name for role in self.roles)
        except Exception as e:
            logger.error(f"Error checking role: {e}")
            return False
    
    def has_permission(self, permission_name):
        try:
            return any(permission.name == permission_name for role in self.roles for permission in role.permissions)
        except Exception as e:
            logger.error(f"Error checking permission: {e}")
            return False
    
    def set_password(self, password):
        self.hashed_password = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.hashed_password, password)
