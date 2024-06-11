from app import app

from flask import render_template

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/system_manager')
def system_manager():
    return render_template('system_manager.html')

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/about')
def about():
    return render_template('about.html')


