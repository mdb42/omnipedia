from app import app
from flask import render_template

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/academics')
def academics():
    return render_template('academics/index.html')
