import os
import secrets
from datetime import datetime
from flask import Flask
from .extensions import db

import dotenv
dotenv.load_dotenv()  # no-op on Azure (env vars set via App Service settings)


def create_app():
    app = Flask(__name__, template_folder='templates')
    app.config['SECRET_KEY'] = secrets.token_hex(16)
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('APPSETTING_SQL_CONNECTION_STRING')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    @app.context_processor
    def inject_now():
        return {'now': datetime.now()}

    from .wiki import wiki as wiki_blueprint
    app.register_blueprint(wiki_blueprint)

    return app


app = create_app()

from . import routes  # noqa: E402, F401
