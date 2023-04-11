# __init__.py
from flask import Flask
import secrets
import os
from app.llm_init import llm_manager

#Local Database Instance
app = Flask(__name__)
app.config['SECRET_KEY'] = secrets.token_hex(16)
from . import routes
