# app/extensions.py
from flask_mail import Mail
from flask_sqlalchemy import SQLAlchemy
import logging
import os

db = SQLAlchemy()
mail = Mail()

# Configure root logger
logging.basicConfig(level=logging.ERROR, handlers=[logging.StreamHandler()])
logging.getLogger().setLevel(logging.ERROR)
logger = logging.getLogger().setLevel(logging.ERROR)


