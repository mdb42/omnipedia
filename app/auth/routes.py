from app import app
from flask import render_template, redirect, url_for, flash
from .forms import LoginForm, RegistrationForm

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        # Login logic goes here
        pass
    return render_template('/auth/login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        # Registration logic goes here
        pass
    return render_template('/auth/register.html', form=form)