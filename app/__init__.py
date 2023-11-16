# __init__.py
from flask import Flask
import secrets
import os

#Local Database Instance
app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
from . import routes
