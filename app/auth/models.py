# app/auth/models.py

from sqlalchemy.orm import relationship
from flask_login import UserMixin
from datetime import datetime, timezone
from app.extensions import db, logger
import bcrypt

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

class Account(db.Model, UserMixin):
    __tablename__ = 'account'
    
    # Identification Fields
    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(36), unique=True, nullable=False, index=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    hashed_password = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(320), unique=True, nullable=False, index=True)
    
    # Activity Fields
    confirmed = db.Column(db.Boolean, default=False, index=True)
    confirmed_on = db.Column(db.DateTime, nullable=True)
    last_login = db.Column(db.DateTime, index=True)
    last_activity = db.Column(db.DateTime, onupdate=datetime.now(timezone.utc))
    
    # Profile Fields
    profile_image_url = db.Column(db.String(255), nullable=True)  # URL to a profile image
    language = db.Column(db.String(50), default='English')  # User's preferred language
    roles = relationship("Role", secondary=account_role, back_populates="accounts")
    
    # Security Fields
    reset_password_token = db.Column(db.String(100), nullable=True)
    reset_password_sent_at = db.Column(db.DateTime, nullable=True)
    failed_login_attempts = db.Column(db.Integer, default=0)  # Track failed login attempts
    account_locked = db.Column(db.Boolean, default=False, index=True)  # Indicate if the account is locked due to security reasons
    
    # Preferences Fields
    email_notifications = db.Column(db.Boolean, default=True)  # User preference for email notifications
    dark_mode = db.Column(db.Boolean, default=False)  # User preference for dark mode
    
    # Audit Fields
    created_at = db.Column(db.DateTime, default=datetime.now(timezone.utc), nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc), nullable=False)
    
    def __repr__(self):
        return f'<Account {self.username}>'
    
    def get_id(self):
        return self.id
    
    def get_roles(self):
        return self.roles
    
    def has_role(self, role_name):
        """
        Check if the account has a specific role.

        Args:
            role_name (str): The name of the role to check.

        Returns:
            bool: True if the account has the role, False otherwise.
        """
        try:
            return any(role.name == role_name for role in self.roles)
        except Exception as e:
            logger.error(f"Error checking role: {e}")
            return False
    
    def has_permission(self, permission_name):
        """
        Check if the account has a specific permission.

        Args:
            permission_name (str): The name of the permission to check.

        Returns:
            bool: True if the account has the permission, False otherwise.
        """
        try:
            return any(permission.name == permission_name for role in self.roles for permission in role.permissions)
        except Exception as e:
            logger.error(f"Error checking permission: {e}")
            return False
    
    def set_password(self, password):
        """
        Set the password for the account.

        Args:
            password (str): The password to set.
        """
        try:
            self.hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        except Exception as e:
            logger.error(f"Error setting password: {e}")
    
    def check_password(self, password):
        """
        Check if the provided password matches the account's password.

        Args:
            password (str): The password to check.

        Returns:
            bool: True if the password is correct, False otherwise.
        """
        try:
            return bcrypt.checkpw(password.encode('utf-8'), self.hashed_password.encode('utf-8'))
        except Exception as e:
            logger.error(f"Error checking password: {e}")
            return False
