# __init__.py
import os
# import dotenv
import secrets

from .auth.models import db

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

from .auth import auth as auth_blueprint
from .library import library as library_blueprint
from .gallery import gallery as gallery_blueprint
from .simulation import simulation as simulation_blueprint

# dotenv.load_dotenv()


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = secrets.token_hex(16)
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('APPSETTING_DB_CONNECTION_STRING')
    db.init_app(app)
    return app

app = create_app()

app.register_blueprint(auth_blueprint)
app.register_blueprint(library_blueprint)
app.register_blueprint(gallery_blueprint)
app.register_blueprint(simulation_blueprint)

from . import routes