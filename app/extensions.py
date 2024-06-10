# extensions.py
from flask_mail import Mail
from flask_sqlalchemy import SQLAlchemy
import logging

db = SQLAlchemy()
mail = Mail()

# Configure root logger
logging.basicConfig(level=logging.INFO, handlers=[logging.StreamHandler()])
logger = logging.getLogger().setLevel(logging.INFO)
