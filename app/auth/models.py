# app/auth/models.py

from sqlalchemy.orm import relationship
from flask_login import UserMixin
from datetime import datetime, timezone
from app.extensions import db, logger
from werkzeug.security import generate_password_hash, check_password_hash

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
    """
    Represents a role for an account.

    Attributes:
        id (int): The unique identifier for the role.
        name (str): The name of the role.
        permissions (list): The permissions associated with the role.
        accounts (list): The accounts associated with the role.
    
    """
    __tablename__ = 'role'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    permissions = db.relationship("Permission", secondary=role_permission, back_populates="roles")
    accounts = db.relationship("Account", secondary=account_role, back_populates="roles")

class Permission(db.Model):
    """
    Represents a permission for an account.

    Attributes:
        id (int): The unique identifier for the permission.
        name (str): The name of the permission.
        roles (list): The roles associated with the permission.
    """
    __tablename__ = 'permission'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    roles = db.relationship("Role", secondary=role_permission, back_populates="permissions")

class Account(db.Model, UserMixin):
    """
    Represents a user account.

    Attributes:
        id (int): The unique identifier for the account.
        public_id (str): The public identifier for the account.
        username (str): The username for the account.
        hashed_password (str): The hashed password for the account.
        email (str): The email address for the account.
        roles (list): The roles associated with the account.
        activation_token (str): The activation token for the account.
        confirmed (bool): Indicates if the account is confirmed.
        confirmed_at (datetime): The date and time when the account was confirmed.
        agreed_tos_at (datetime): The date and time when the account agreed to the terms of service.
        last_login_at (datetime): The date and time of the last login.
        last_login_ip (str): The IP address of the last login.
        current_login_at (datetime): The date and time of the current login.
        current_login_ip (str): The IP address of the current login.
        reset_password_token (str): The reset password token for the account.
        reset_password_sent_at (datetime): The date and time when the reset password token was sent.
        failed_login_attempts (int): The number of failed login attempts.
        account_locked (bool): Indicates if the account is locked.
        account_locked_at (datetime): The date and time when the account was locked.
        account_locked_until (datetime): The date and time when the account will be unlocked.
        created_at (datetime): The date and time when the account was created.
        updated_at (datetime): The date and time when the account was last updated.
    """

    __tablename__ = 'account'
    
    # Identification Fields
    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(36), unique=True, nullable=False, index=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    hashed_password = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(320), unique=True, nullable=False, index=True)
    roles = relationship("Role", secondary=account_role, back_populates="accounts")

    # Confirmation Fields
    activation_token = db.Column(db.String(255), nullable=True)
    confirmed = db.Column(db.Boolean, default=False, index=True)
    confirmed_at = db.Column(db.DateTime, nullable=True)
    agreed_tos_at = db.Column(db.DateTime, nullable=True)

    # Activity Fields
    last_login_at = db.Column(db.DateTime, index=True)
    last_login_ip = db.Column(db.String(45), nullable=True)
    current_login_at = db.Column(db.DateTime, index=True)
    current_login_ip = db.Column(db.String(45), nullable=True)
    
    # Security Fields
    reset_password_token = db.Column(db.String(100), nullable=True)
    reset_password_sent_at = db.Column(db.DateTime, nullable=True)
    failed_login_attempts = db.Column(db.Integer, default=0)  # Track failed login attempts
    account_locked = db.Column(db.Boolean, default=False, index=True)  # Indicate if the account is locked due to security reasons
    account_locked_at = db.Column(db.DateTime, nullable=True)  # Track when the account was locked
    account_locked_until = db.Column(db.DateTime, nullable=True)  # Track when the account will be unlocked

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
        self.hashed_password = generate_password_hash(password)

    def check_password(self, password):
        """
        Check if the provided password matches the account's password.

        Args:
            password (str): The password to check.

        Returns:
            bool: True if the password is correct, False otherwise.
        """
        return check_password_hash(self.hashed_password, password)
