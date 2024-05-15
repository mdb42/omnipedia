from . import auth
from flask import render_template, redirect, url_for, flash
from .forms import LoginForm, RegistrationForm

@auth.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        # Login logic goes here
        pass
    return render_template('/auth/login.html', form=form)

@auth.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        # Registration logic goes here
        pass
    return render_template('/auth/register.html', form=form)