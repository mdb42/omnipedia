from .extensions import db
from app import app
from app.models import User
from app.forms import LoginForm, RegistrationForm, MessageForm
from flask import Flask, render_template, redirect, url_for, flash, session
from better_profanity import profanity

@app.route('/')
def index():
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    return render_template('index.html', user=user)

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        # Add this line to load the profanity words
        profanity.load_censor_words()

        if profanity.contains_profanity(form.username.data):
            flash('Your username contains inappropriate words. Please choose a different username.', 'danger')
            return redirect(url_for('register'))
        
        user = User(email=form.email.data,
                    username=form.username.data,
                    openai_api_key=form.openai_api_key.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash('Congratulations! You\'re registered!', 'info')
        return redirect(url_for('login'))
    return render_template('register.html', title='Register', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    form = LoginForm()
    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            # Log the user in and redirect them to a protected page
            session['user_id'] = user.id
            flash(f'Welcome, {user.username}! You are now logged in.', 'success')
            return redirect(url_for('index'))
        else:
            # Handle the case when the login credentials are incorrect
            flash('Invalid username or password. Please try again.', 'error')
    return render_template('login.html', form=form, user=user)

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))

@app.route('/users')
def users():
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    else:
        flash("You need to log in to access this page.", "error")
        return redirect(url_for('login'))  
    all_users = User.query.all()
    return render_template('users.html', users=all_users)

@app.route('/chat')
def chat():
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    else:
        flash("You need to log in to access this page.", "error")
        return redirect(url_for('login'))    
    return render_template('chat.html', user=user)

@app.route('/compose')
def compose():
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    else:
        flash("You need to log in to access this page.", "error")
        return redirect(url_for('login'))  
    return render_template('compose.html', user=user)

@app.route('/account')
def account():
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    else:
        flash("You need to log in to access this page.", "error")
        return redirect(url_for('login'))  
    return render_template('account.html', user=user)

@app.route('/profile')
def profile():
    user = None
    if 'user_id' in session:
        user = User.query.get(session['user_id'])
    else:
        flash("You need to log in to access this page.", "error")
        return redirect(url_for('login'))  
    return render_template('profile.html', user=user)
