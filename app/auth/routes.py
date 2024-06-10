from . import auth
from flask import render_template, redirect, url_for, flash
from .models import Account, Role, Permission
from app.extensions import db, mail
from .forms import LoginForm, RegistrationForm
from werkzeug.security import generate_password_hash
import bcrypt
from flask_login import login_user
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer
from flask import current_app
from datetime import datetime, timezone
import secrets

@auth.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = Account.query.filter_by(username=form.username.data).first()
        if user and bcrypt.checkpw(form.password.data.encode('utf-8'), user.hashed_password.encode('utf-8')):
            login_user(user)
            flash('You have successfully logged in.', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password.', 'error')
    return render_template('/auth/login.html', form=form)

@auth.route('/logout')
def logout():
    # Logout logic goes here
    pass
    return render_template('/auth/logout.html')


@auth.route('/register', methods=['GET', 'POST'])
def register():
    print("Registering new account")
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    form = RegistrationForm()
    if form.validate_on_submit():
        try:
            password = form.password.data.encode('utf-8')  # bcrypt requires the password to be bytes
            hashed_password = bcrypt.hashpw(password, bcrypt.gensalt()).decode('utf-8')
            new_account = Account(
                username=form.username.data,
                email=form.email.data,
                hashed_password=hashed_password,
                public_id=str(secrets.token_hex(16)),
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc)
            )
            
            # Check if username or email already exists
            existing_user = Account.query.filter_by(username=new_account.username).first()
            if existing_user:
                flash('Username already exists. Please choose a different one.', 'error')
                return render_template('/auth/register.html', form=form)
            
            existing_email = Account.query.filter_by(email=new_account.email).first()
            if existing_email:
                flash('Email already registered. Please use a different one or login.', 'error')
                return render_template('/auth/register.html', form=form)
            
            db.session.add(new_account)
            print(f"Session added: {new_account}")
            db.session.commit()
            print(f"Session committed: {new_account}")

            # Generate confirmation token and send confirmation email
            token = s.dumps(new_account.email, salt='email-confirm')
            print(f"Token: {token}")
            confirm_url = url_for('auth.confirm_email', token=token, _external=True)
            print(f"Confirm URL: {confirm_url}")
            html = render_template('auth/account_activation.html', confirm_url=confirm_url)
            print(f"HTML: {html}")
            subject = "Please confirm your email"
            print(f"Subject: {subject}")
            send_email(new_account.email, subject, html)
            print("Email sent")

            flash('Thanks for registering! Email confirmation coming soon.', 'success')
            return redirect(url_for('auth.confirm_email', token=token))
        except Exception as e:
            db.session.rollback()
            flash('An unexpected error occurred. Please try again.', 'error')
            print(e)
    
    return render_template('/auth/register.html', form=form)


def send_email(to, subject, template):
    msg = Message(
        subject,
        recipients=[to],
        html=template,
        # sender=current_app.config['MAIL_DEFAULT_SENDER']
    )
    # mail.send(msg)
    # print(f"Email sent to {to} with subject: {subject}")

@auth.route('/confirm/<token>')
def confirm_email(token):
    try:
        s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
        email = s.loads(token, salt='email-confirm', max_age=3600)
        user = Account.query.filter_by(email=email).first()
        user.email_confirmed = True
        db.session.add(user)
        db.session.commit()
        # flash('Email confirmed. Thanks!', 'success')
    except Exception as e:
        flash('The confirmation link is invalid or has expired.', 'error')
    return redirect(url_for('index'))

@auth.route('/unconfirmed')
def unconfirmed():
    return render_template('/auth/unconfirmed.html')

@auth.route('/account_activation')
def account_activation():
    return render_template('/auth/account_activation.html')

@auth.route('/resend_confirmation')
def resend_confirmation():
    return render_template('/auth/resend_confirmation.html')

@auth.route('/forgot_password')
def forgot_password():
    return render_template('/auth/forgot_password.html')

@auth.route('/reset_password')
def reset_password():
    return render_template('/auth/reset_password.html')

@auth.route('/change_password')
def change_password():
    return render_template('/auth/change_password.html')

@auth.route('/profile')
def profile():
    return render_template('/auth/profile.html')

@auth.route('/edit_profile')
def edit_profile():
    return render_template('/auth/edit_profile.html')

@auth.route('/delete_account')
def delete_account():
    return render_template('/auth/delete_account.html')

@auth.route('/roles')
def roles():
    roles = Role.query.all()
    return render_template('/auth/roles.html', roles=roles)

@auth.route('/permissions')
def permissions():
    permissions = Permission.query.all()
    return render_template('/auth/permissions.html', permissions=permissions)

@auth.route('/settings')
def settings():
    # User settings logic goes here
    pass
    return render_template('/auth/settings.html')

@auth.route('/account_admin')
def account_admin():
    accounts = Account.query.all()
    return render_template('/auth/account_admin.html', accounts=accounts)

