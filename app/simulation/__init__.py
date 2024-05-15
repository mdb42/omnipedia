# simulation/__init__.py
from flask import Blueprint
simulation = Blueprint('simulation', __name__)

from . import routes
