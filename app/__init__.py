# __init__.py
import secrets

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)


# db = SQLAlchemy(app)


from . import routes
from .gallery import routes
from .simulation import routes
from .auth import routes
from .library import routes
