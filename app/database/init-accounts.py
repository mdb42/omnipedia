# app/database/init-accounts.py
import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Add the project root directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from auth.models import Base, Account, Role, Permission, role_permission, account_role

# Load environment variables
load_dotenv()

# Set the DB_CONNECTION_STRING
connection_string = os.getenv('DB_CONNECTION_STRING')

# Create an engine, drop everything, and create the tables anew
engine = create_engine(connection_string, echo=True)
Base.metadata.drop_all(engine, tables=[Account.__table__, Role.__table__, Permission.__table__, role_permission, account_role])
Base.metadata.create_all(engine)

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
        Account(username='community_user_0', hashed_password='password', email='community@test.net', display_name='Community User'),
        Account(username='creator_user_0', hashed_password='password', email='creator@test.net', display_name='Creator User'),
        Account(username='admin_user_0', hashed_password='password', email='admin@test.net', display_name='Admin User'),
        Account(username='owner_user_0', hashed_password='password', email='owner@test.net', display_name='Owner User')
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
