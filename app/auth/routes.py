from . import auth

import os
from flask import render_template, redirect, url_for, flash
from .models import Account, Role, Permission
from app.extensions import db, mail
from .forms import LoginForm, RegistrationForm, ChangePasswordForm, PasswordResetRequestForm, PasswordResetForm
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer
from flask import current_app
from datetime import datetime, timezone, timedelta
import secrets
from sqlalchemy import or_
from flask import request, session
from itsdangerous import SignatureExpired, BadSignature

@auth.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = Account.query.filter_by(username=form.username.data).first()
        if user:
            # Check if the account is locked and the lock duration has not expired
            if user.account_locked and datetime.now(timezone.utc) < user.account_locked_until.replace(tzinfo=timezone.utc):
                flash('Your account is locked. Please try again later.', 'error')
                return render_template('/auth/login.html', form=form)

            if check_password_hash(user.hashed_password, form.password.data) and user.confirmed:
                login_user(user)
                session['username'] = user.username
                session['logged_in'] = True
                session['public_id'] = user.public_id
                session['email'] = user.email
                session['confirmed'] = user.confirmed
                session['system_manager'] = user.has_permission('admin_management')
                session['content_manager'] = user.has_permission('content_management')
                session['account_manager'] = user.has_permission('account_management')
                session['content_reviewer'] = user.has_permission('content_feedback')
                session['theme'] = 'light'  # Default to light theme                
                # Reset failed login attempts
                user.failed_login_attempts = 0
                db.session.commit()

                return redirect(url_for('index'))
            else:
                flash('Invalid username or password.', 'error')
                user.failed_login_attempts += 1
                user.last_failed_login = datetime.now(timezone.utc)
                if user.failed_login_attempts >= 5:
                    user.account_locked = True
                    user.account_locked_at = datetime.now(timezone.utc)
                    user.account_locked_until = user.account_locked_at + timedelta(days=1)
                    flash('Your account has been locked due to too many failed login attempts.', 'error')
                db.session.commit()

    return render_template('/auth/login.html', form=form)

@auth.route('/logout')
@login_required
def logout():
    # TODO: Clear session data but preserve theme preference if necessary
    # Consider adding a message or redirecting to a specific page after logout
    logout_user()
    session.clear()
    return render_template('/index.html')

# Registration
@auth.route('/register', methods=['GET', 'POST'])
def register():
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    form = RegistrationForm()
    if form.validate_on_submit():
        password = form.password.data
        hashed_password = generate_password_hash(password)
        new_account = Account(
            username=form.username.data,
            email=form.email.data,
            hashed_password=hashed_password,
            public_id=str(secrets.token_hex(16)),
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            activation_token=s.dumps(form.email.data, salt='email-confirm')
        )

        existing_user = Account.query.filter(or_(Account.username == new_account.username, Account.email == new_account.email)).first()
        if existing_user:
            flash('Username or email already exists. Please choose a different one.', 'error')
            return render_template('/auth/register.html', form=form)

        db.session.add(new_account)
        db.session.commit()

        token = s.dumps(new_account.email, salt='email-confirm')
        send_confirmation_email(new_account, token)

        return redirect(url_for('auth.activation'))
    return render_template('/auth/register.html', form=form)

@auth.route('/activation')
def activation():
    # TODO: Create a more user-friendly activation page with clear instructions
    return render_template('/auth/activation.html')

def send_confirmation_email(user, token):
    msg = Message(
        'Account Confirmation',
        sender='Omnipedia Tech <DoNotReply@omnipedia.tech>',
        recipients=[os.environ.get('APPSETTING_TEST_EMAIL_ADDRESS')] # Update before deployment
    )
    msg.html = render_template(
        'auth/confirmation_email.html', 
        token=token, 
        email=user.email, 
        username=user.username, 
        year=datetime.now().year
    )
    try:
        mail.send(msg)
        flash('A confirmation link has been sent to your email address.', 'success')
    except Exception as e:
        print(f'Failed to send email: {e}')
        flash('Failed to send confirmation email.', 'error')
    return 'Confirmation email sent!'

@auth.route('/confirmation_resend')
def confirmation_resend():
    # TODO: Implement functionality to resend confirmation email
    return render_template('/auth/confirmation_resend.html')

@auth.route('/confirmation/<token>')
def confirmation(token):
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        email = s.loads(token, salt='email-confirm', max_age=86400)
    except (SignatureExpired, BadSignature):
        flash('The confirmation link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.confirmation_invalid'))

    user = Account.query.filter_by(email=email).first()
    if user:
        user.confirmed = True
        user.confirmed_at = datetime.now(timezone.utc)
        db.session.commit()
        flash('Your account has been confirmed.', 'success')
        return redirect(url_for('auth.confirmed'))
    else:
        flash('User not found.', 'danger')
        return redirect(url_for('auth.confirmation_invalid'))

@auth.route('/confirmed')
def confirmed():
    # TODO: Provide tips or guidance for new users after confirming their email
    return render_template('/auth/confirmed.html')

@auth.route('/confirmation_invalid')
def confirmation_invalid():
    # TODO: Implement logic to handle invalid or expired confirmation links
    return render_template('/auth/confirmation_invalid.html')

# Password Reset Request
@auth.route('/password_reset_request', methods=['GET', 'POST'])
def password_reset_request():
    form = PasswordResetRequestForm()
    if form.validate_on_submit():
        user = Account.query.filter_by(email=form.email.data).first()
        if user:
            s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
            token = s.dumps(user.email, salt='password-reset-salt')
            send_password_reset_email(user, token)
            flash('An email with password reset instructions has been sent to your email address.', 'info')
        else:
            flash('Email address not found.', 'error')
    return render_template('auth/password_reset_request.html', form=form)

def send_password_reset_email(user, token):
    msg = Message(
        'Password Reset Instructions',
        sender='Omnipedia Tech <DoNotReply@omnipedia.tech>',
        recipients=[os.environ.get('APPSETTING_TEST_EMAIL_ADDRESS')] # Update before deployment
    )
    msg.html = render_template(
        'auth/password_reset_email.html', 
        token=token, 
        email=user.email,
        username=user.username,
        year=datetime.now().year
    )
    try:
        mail.send(msg)
        flash('A password reset link has been sent to your email address.', 'success')
    except Exception as e:
        print(f'Failed to send email: {e}')
        flash('Failed to send password reset email.', 'error')
    return 'Password Reset Email Sent!'

@auth.route('/password_reset/<token>', methods=['GET', 'POST'])
def password_reset(token):
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        email = s.loads(token, salt='password-reset-salt', max_age=86400)
    except (SignatureExpired, BadSignature):
        flash('The password reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.password_reset_request'))

    user = Account.query.filter_by(email=email).first()
    if user:
        form = PasswordResetForm()
        if form.validate_on_submit():
            user.hashed_password = generate_password_hash(form.password.data)
            db.session.commit()
            flash('Your password has been reset.', 'success')
            return redirect(url_for('auth.login'))
        return render_template('auth/password_reset.html', form=form, token=token)
    else:
        flash('User not found.', 'danger')
        return redirect(url_for('auth.password_reset_request'))

# Security
@auth.route('/report_unexpected_email')
def report_unexpected_email():
    # TODO: Implement handling for reports of unexpected emails
    username = request.args.get('username')
    email = request.args.get('email')

    # TODO: Flag the account for suspicious behavior or removal

    return render_template('auth/report_unexpected_email.html', username=username, email=email)

# Account Related Interfaces
@auth.route('/profile')
@login_required
def profile():
    # TODO: Implement profile page functionality
    return render_template('/auth/profile.html')

@auth.route('/settings')
@login_required
def settings():
    # TODO: Implement settings page functionality
    return render_template('/auth/settings.html')

@auth.route('/change_email')
@login_required
def change_email():
    # TODO: Implement email change functionality
    return render_template('/auth/change_email.html')

@auth.route('/password_change', methods=['GET', 'POST'])
@login_required
def password_change():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        # TODO: Implement password change functionality
        pass
    return render_template('/auth/password_change.html', form=form)

@auth.route('/delete_account')
@login_required
def delete_account():
    # TODO: Implement account deletion functionality
    return render_template('/auth/delete_account.html')

@auth.route('/account_manager')
@login_required
def account_manager():
    # TODO: Implement account management functionality for admin users
    accounts = Account.query.all()
    return render_template('/auth/account_manager.html', accounts=accounts)
