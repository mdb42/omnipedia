# __init__.py
from flask import Flask
import secrets
from .auth import auth as auth_blueprint

app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
app.register_blueprint(auth_blueprint)

from . import routes
from . import routes_ml
from . import routes_math
from . import extensions
