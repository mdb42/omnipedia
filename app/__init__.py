# __init__.py
import secrets

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

from .auth import auth as auth_blueprint
from .library import library as library_blueprint
from .gallery import gallery as gallery_blueprint
from .simulation import simulation as simulation_blueprint


app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)

app.register_blueprint(auth_blueprint)
app.register_blueprint(library_blueprint)
app.register_blueprint(gallery_blueprint)
app.register_blueprint(simulation_blueprint)

# db = SQLAlchemy(app)

from . import routes