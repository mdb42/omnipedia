# platform/__init__.py
from flask import Blueprint
platform = Blueprint('platform', __name__)

from . import routes
