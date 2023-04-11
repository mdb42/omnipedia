# __init__.py
from flask import Flask
import secrets
import os
from app.extensions import db
from app.llm_init import llm_manager
from azure.identity import DefaultAzureCredential
from msal import ConfidentialClientApplication

#Local Database Instance
app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

# Attempted ODBC connection to Azure SQL
#app = Flask(__name__)
#app.config['SECRET_KEY'] = secrets.token_hex(16)

# Replace these with your Azure SQL Server and database details
#server = "omniverse-sql.database.windows.net"
#database = "users"
#tenant_id = "<removed>"

# Get an access token for Azure SQL
#authority = f"https://login.microsoftonline.com/{tenant_id}"
#confidential_app = ConfidentialClientApplication(
#    client_id="<removed>",
#    client_credential="<removed>",
#    authority=authority
#)
#scopes = ["https://database.windows.net//.default"]
#result = confidential_app.acquire_token_for_client(scopes)

#if "access_token" in result:
#    access_token = result["access_token"]
#else:
#    print("Error acquiring token:", result.get("error"))
#    print("Error description:", result.get("error_description"))
#    raise ValueError("Failed to acquire Azure AD access token")

# Update the connection string to use Azure AD authentication
#cconnection_string = f"mssql+pyodbc://{server}/{database}?driver=ODBC Driver 17 for SQL Server&AccessToken={access_token}"

#app.config["SQLALCHEMY_DATABASE_URI"] = connection_string
#app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
#db.init_app(app)

from . import routes
