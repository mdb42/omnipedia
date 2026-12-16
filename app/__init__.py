import os
import secrets
from datetime import datetime
from flask import Flask

import dotenv
dotenv.load_dotenv()  # no-op on Azure (env vars set via App Service settings)


def create_app():
    app = Flask(__name__, template_folder='templates')
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or secrets.token_hex(16)

    # Each request pins one content generation before anything else runs (app/site.py).
    from .site import capture
    app.before_request(capture)

    @app.context_processor
    def inject_now():
        return {'now': datetime.now()}

    return app


app = create_app()

from . import routes  # noqa: E402, F401
from . import crawlers  # noqa: E402, F401
from . import responses  # noqa: E402, F401
from . import mcp  # noqa: E402, F401
from . import ratelimit  # noqa: E402, F401
