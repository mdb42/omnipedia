# app/auth/models.py
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Table
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime, timezone

Base = declarative_base()

# Association table for Role-Permission Many-to-Many relationship
role_permission = Table(
    'role_permission', Base.metadata,
    Column('role_id', Integer, ForeignKey('role.id'), primary_key=True),
    Column('permission_id', Integer, ForeignKey('permission.id'), primary_key=True)
)

# Association table for Account-Role Many-to-Many relationship
account_role = Table(
    'account_role', Base.metadata,
    Column('account_id', Integer, ForeignKey('account.id'), primary_key=True),
    Column('role_id', Integer, ForeignKey('role.id'), primary_key=True)
)

class Role(Base):
    __tablename__ = 'role'
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    permissions = relationship("Permission", secondary=role_permission, back_populates="roles")
    accounts = relationship("Account", secondary=account_role, back_populates="roles")

class Permission(Base):
    __tablename__ = 'permission'
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    roles = relationship("Role", secondary=role_permission, back_populates="permissions")

class Account(Base):
    __tablename__ = 'account'
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    email = Column(String(100), unique=True, nullable=False, index=True)
    display_name = Column(String(100), nullable=True)
    registration_date = Column(DateTime, default=datetime.now(timezone.utc))
    last_login = Column(DateTime)
    last_activity = Column(DateTime, onupdate=datetime.now(timezone.utc))
    status = Column(String(50), default='active', nullable=False)
    profile_image_url = Column(String(255), nullable=True)  # URL to a profile image
    bio = Column(String(1000), nullable=True)  # Short biography or description
    time_zone = Column(String(50), nullable=True)  # User's preferred time zone
    language = Column(String(50), default='English')  # User's preferred language
    roles = relationship("Role", secondary=account_role, back_populates="accounts")

