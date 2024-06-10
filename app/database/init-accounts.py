# app/database/init-accounts.py
import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv
import bcrypt
import uuid
from datetime import datetime, timezone

# Add the project root directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# Adjust the import statement to match the actual location of the auth package
from app.auth.models import db, Account, Role, Permission, role_permission, account_role

# Load environment variables
load_dotenv()

# Use the APPSETTING_DB_CONNECTION_STRING for test or deployment
# Adjust to AZURE_DB_CONNECTION_STRING for affecting live database
connection_string = os.getenv('AZURE_DB_CONNECTION_STRING')

# Create an engine, drop everything, and create the tables anew
engine = create_engine(connection_string, echo=True)
db.metadata.drop_all(engine, tables=[Account.__table__, Role.__table__, Permission.__table__, role_permission, account_role])
db.metadata.create_all(engine)

# Create initial data
Session = sessionmaker(bind=engine)
session = Session()

try:
    connection = engine.connect()
    print("Successfully connected!")

    ############################################
    # Account management data
    ############################################
    
    # Role definitions
    roles = [
        Role(name='owner'),  # Root admin
        Role(name='admin'),  # Account management
        Role(name='creator'),  # Content management
        Role(name='community')  # Content feedback
    ]
    session.add_all(roles)
    session.commit()
    
    # Permission definitions
    permissions = [
        Permission(name='content_feedback'),
        Permission(name='content_management'),
        Permission(name='account_management'),
        Permission(name='admin_management')
    ]
    session.add_all(permissions)
    session.commit()
    
    # Assign permissions to roles
    role_permissions = {
        'owner': ['content_feedback', 'content_management', 'account_management', 'admin_management'],
        'admin': ['content_feedback', 'content_management', 'account_management'],
        'creator': ['content_feedback', 'content_management'],
        'community': ['content_feedback']
    }
    
    for role in roles:
        for perm_name in role_permissions[role.name]:
            permission = session.query(Permission).filter_by(name=perm_name).one()
            role.permissions.append(permission)
    session.commit()

    ############################################
    # Create test accounts
    ############################################
    accounts = [
        Account(
            username='community_user_0',
            hashed_password=bcrypt.hashpw('password'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8'),
            email='community@test.net',
            public_id=str(uuid.uuid4()),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        ),
        Account(
            username='creator_user_0',
            hashed_password=bcrypt.hashpw('password'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8'),
            email='creator@test.net',
            public_id=str(uuid.uuid4()),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        ),
        Account(
            username='admin_user_0',
            hashed_password=bcrypt.hashpw('password'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8'),
            email='admin@test.net',
            public_id=str(uuid.uuid4()),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        ),
        Account(
            username='owner_user_0',
            hashed_password=bcrypt.hashpw('password'.encode('utf-8'), bcrypt.gensalt()).decode('utf-8'),
            email='owner@test.net',
            public_id=str(uuid.uuid4()),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
    ]
    session.add_all(accounts)
    session.commit()

    # Assign roles to accounts
    account_roles = {
        'community_user_0': 'community',
        'creator_user_0': 'creator',
        'admin_user_0': 'admin',
        'owner_user_0': 'owner'
    }
    
    for account in accounts:
        role_name = account_roles[account.username]
        role = session.query(Role).filter_by(name=role_name).one()
        account.roles.append(role)
    session.commit()

    ############################################
    # Query the database for confirmation
    ############################################
    roles = session.query(Role).all()
    print("Roles:")
    for role in roles:
        print(f"ID: {role.id}, Name: {role.name}")
        
    accounts = session.query(Account).all()
    print("Accounts:")
    for account in accounts:
        print(f"ID: {account.id}, Username: {account.username}")

    connection.close()
except SQLAlchemyError as e:
    print("Error occurred:", e)
    connection.close()
finally:
    session.close()
    engine.dispose()
    print("Session closed and engine disposed")
