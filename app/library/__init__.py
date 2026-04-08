# app/library/__init__.py
from flask import Blueprint
library = Blueprint('library', __name__)

from . import routes
