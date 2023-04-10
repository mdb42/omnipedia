# __init__.py
from flask import Flask
import secrets
from app.extensions import db
from app.llm_init import llm_manager

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mssql+pyodbc://<username>:<password>@omniverse-sql.database.windows.net/<database_name>?driver=ODBC+Driver+17+for+SQL+Server'

app.config['SQLALCHEMY_DATABASE_URI'] = (
    "mssql+pyodbc://<username>:<password>@tcp:omniverse-sql.database.windows.net,1433;"
    "Initial Catalog=users;"
    "Persist Security Info=False;"
    "MultipleActiveResultSets=False;"
    "Encrypt=True;"
    "TrustServerCertificate=False;"
    "Connection Timeout=30;"
    "Driver={ODBC Driver 17 for SQL Server}"
)


# app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

from . import routes
