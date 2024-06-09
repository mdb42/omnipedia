from . import auth
from flask import render_template, redirect, url_for, flash
from .models import Account, Role, Permission
from .forms import LoginForm, RegistrationForm

@auth.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        # Login logic goes here
        pass
    return render_template('/auth/login.html', form=form)

@auth.route('/logout')
def logout():
    # Logout logic goes here
    pass
    return render_template('/auth/logout.html')

@auth.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        # Registration logic goes here
        pass
    return render_template('/auth/register.html', form=form)

@auth.route('/settings')
def settings():
    # User settings logic goes here
    pass
    return render_template('/auth/settings.html')

@auth.route('/account_admin')
def account_admin():
    accounts = Account.query.all()
    return render_template('/auth/account_admin.html', accounts=accounts)

