# __init__.py
import os
import secrets
from flask import Flask
from flask_login import LoginManager
from flask_mail import Message
from .extensions import db, mail
from .auth import auth as auth_blueprint
from .library import library as library_blueprint
from .gallery import gallery as gallery_blueprint
from .simulation import simulation as simulation_blueprint

# import dotenv # Comment out for deployment
# dotenv.load_dotenv() # Comment out for deployment

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = secrets.token_hex(16)
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('APPSETTING_DB_CONNECTION_STRING')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['MAIL_SERVER'] = os.environ.get('APPSETTING_MAIL_SERVER')
    app.config['MAIL_PORT'] = os.environ.get('APPSETTING_MAIL_PORT')
    app.config['MAIL_USE_TLS'] = os.environ.get('APPSETTING_MAIL_USE_TLS')
    app.config['MAIL_USERNAME'] = os.environ.get('APPSETTING_MAIL_USERNAME')
    app.config['MAIL_PASSWORD'] = os.environ.get('APPSETTING_MAIL_PASSWORD')
    app.config['TEST_MAIL_ADDRESS'] = os.environ.get('APPSETTING_TEST_EMAIL_ADDRESS')

    db.init_app(app)
    mail.init_app(app)

    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'  # assuming 'auth.login' is your login view
    login_manager.init_app(app)

    from .auth.models import Account  # Import here to avoid circular import

    @login_manager.user_loader
    def load_user(account_id):
        return Account.query.get(int(account_id))
    
    return app

app = create_app()

app.register_blueprint(auth_blueprint)
app.register_blueprint(library_blueprint)
app.register_blueprint(gallery_blueprint)
app.register_blueprint(simulation_blueprint)

from . import routes