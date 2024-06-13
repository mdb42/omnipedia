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

@app.route('/subscribe_newsletter')
def subscribe_newsletter():
    return render_template('subscribe_newsletter.html')

@app.route('/send-test-email')
def send_test_email():
    msg = Message(
        'Hello from Flask-Mail',
        sender='Omnipedia Tech <NoReply@omnipedia.tech>',
        recipients=['owner@example.com']
    )

    # Plain text body
    msg.body = 'This is a test email sent from a Flask application.'

    # HTML body
    msg.html = render_template('test_email.html')

    mail.send(msg)
    return 'Test email sent!'

@app.errorhandler(OperationalError)
def connection_error(error):
    print(f"Connection error: {error}")
    return render_template('connection_error.html')

@app.route('/toggle_theme')
def toggle_theme():
    current_theme = session.get('theme', 'light')
    session['theme'] = 'dark' if current_theme == 'light' else 'light'
    return redirect(request.referrer or url_for('index'))

