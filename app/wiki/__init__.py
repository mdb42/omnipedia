from flask import Blueprint

wiki = Blueprint('wiki', __name__, url_prefix='/wiki')

from . import routes, api  # noqa: E402, F401
