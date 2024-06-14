from app import app
from flask_mail import Message
from flask import render_template, session, redirect, request, url_for
from app.extensions import mail
from sqlalchemy.exc import OperationalError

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

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.errorhandler(OperationalError)
def connection_error(error):
    print(f"Connection error: {error}")
    return render_template('connection_error.html')

@app.route('/toggle_theme')
def toggle_theme():
    current_theme = session.get('theme', 'light')
    session['theme'] = 'dark' if current_theme == 'light' else 'light'
    return redirect(request.referrer or url_for('index'))

@app.route('/gallery_roadmap')
def gallery_roadmap():
    return render_template('gallery_roadmap.html')

@app.route('/library_roadmap')
def library_roadmap():
    return render_template('library_roadmap.html')

@app.route('/simulation_roadmap')
def simulation_roadmap():
    return render_template('simulation_roadmap.html')

@app.route('/tos')
def tos():
    return render_template('tos.html')

