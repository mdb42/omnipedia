# app/auth/routes.py

from . import auth
import os
from flask import render_template, redirect, url_for, flash, request, session, current_app
from .models import Account, Role, Permission
from app.extensions import db, mail
from .forms import LoginForm, RegistrationForm, ChangePasswordForm, PasswordResetRequestForm, PasswordResetForm, EditAccountForm, EditProfileForm
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, logout_user, login_required, current_user
from flask_mail import Message
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from datetime import datetime, timezone, timedelta
import secrets
from sqlalchemy import or_

@auth.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = Account.query.filter_by(username=form.username.data).first()
        if user:
            if user.account_locked and datetime.now(timezone.utc) < user.account_locked_until.replace(tzinfo=timezone.utc):
                flash('Your account is locked. Please try again later.', 'error')
                return render_template('/auth/login.html', form=form)

            if user.check_password(form.password.data) and user.confirmed:
                login_user(user)
                user.last_login_at = user.current_login_at
                user.last_login_ip = user.current_login_ip
                user.current_login_at = datetime.now(timezone.utc)
                user.current_login_ip = request.remote_addr
                user.failed_login_attempts = 0

                session['username'] = user.username
                session['logged_in'] = True
                session['account_id'] = user.id
                session['public_id'] = user.public_id
                session['email'] = user.email
                session['confirmed'] = user.confirmed
                session['system_manager'] = user.has_permission('admin_management')
                session['content_manager'] = user.has_permission('content_management')
                session['account_manager'] = user.has_permission('account_management')
                session['content_reviewer'] = user.has_permission('content_feedback')
                session['theme'] = 'light'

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
    logout_user()
    session.clear()
    return redirect(url_for('index'))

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
    return render_template('/auth/activation.html')

def send_confirmation_email(user, token):
    msg = Message(
        'Account Confirmation',
        sender='Omnipedia Tech <DoNotReply@omnipedia.tech>',
        recipients=[os.environ.get('APPSETTING_TEST_EMAIL_ADDRESS')] # Change to user.email for production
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
    s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    email = request.args.get('email')
    user = Account.query.filter_by(email=email).first()
    if user:
        token = s.dumps(user.email, salt='email-confirm')
        send_confirmation_email(user, token)
    else:
        flash('User not found.', 'danger')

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
    return render_template('/auth/confirmed.html')

@auth.route('/confirmation_invalid')
def confirmation_invalid():
    return render_template('/auth/confirmation_invalid.html')

@auth.route('/password_reset_request', methods=['GET', 'POST'])
def password_reset_request():
    form = PasswordResetRequestForm()
    if form.validate_on_submit():
        user = Account.query.filter_by(email=form.email.data).first()
        if user:
            s = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
            token = s.dumps(user.email, salt='password-reset-salt')
            send_password_reset_email(user, token)
        else:
            flash('Email address not found.', 'error')
    return render_template('auth/password_reset_request.html', form=form)

def send_password_reset_email(user, token):
    msg = Message(
        'Password Reset Instructions',
        sender='Omnipedia Tech <DoNotReply@omnipedia.tech>',
        recipients=[os.environ.get('APPSETTING_TEST_EMAIL_ADDRESS')] # Change to user.email for production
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
        email = s.loads(token, salt='password-reset-salt', max_age=3600)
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

@auth.route('/report_unexpected_email')
def report_unexpected_email():
    username = request.args.get('username')
    email = request.args.get('email')
    return render_template('auth/report_unexpected_email.html', username=username, email=email)

@auth.route('/profile/<public_id>')
def profile(public_id):
    user = Account.query.filter_by(public_id=public_id).first_or_404()
    return render_template('auth/profile.html', user=user)

@auth.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = EditProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.username = form.username.data
        current_user.email = form.email.data
        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('auth.profile', public_id=session.get('public_id')))
    return render_template('/auth/edit_profile.html', form=form)


@auth.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    form = EditAccountForm(obj=current_user)
    if form.validate_on_submit():
        current_user.username = form.username.data
        current_user.email = form.email.data
        db.session.commit()
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('auth.settings'))
    return render_template('auth/settings.html', form=form)

@auth.route('/password_change', methods=['GET', 'POST'])
@login_required
def password_change():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        current_user.set_password(form.new_password.data)
        db.session.commit()
        flash('Your password has been changed.', 'success')
        return redirect(url_for('auth.profile', public_id=session.get('public_id')))
    return render_template('/auth/password_change.html', form=form)

@auth.route('/account_manager')
@login_required
def account_manager():
    accounts = Account.query.all()
    return render_template('/auth/account_manager.html', accounts=accounts)

@auth.route('/edit_account/<int:account_id>', methods=['GET', 'POST'])
@login_required
def edit_account(account_id):
    account = Account.query.get_or_404(account_id)
    form = EditAccountForm(obj=account)
    if form.validate_on_submit():
        account.username = form.username.data
        account.email = form.email.data
        # Update other fields as necessary
        db.session.commit()
        flash('Account updated successfully.', 'success')
        return redirect(url_for('auth.account_manager'))
    return render_template('/auth/edit_account.html', form=form, account=account)

@auth.route('/lock_account/<int:account_id>')
@login_required
def lock_account(account_id):
    account = Account.query.get_or_404(account_id)
    if account.account_locked:
        account.account_locked = False
        account.account_locked_until = None
        flash('Account unlocked successfully.', 'success')
    else:
        account.account_locked = True
        account.account_locked_at = datetime.now(timezone.utc)
        account.account_locked_until = account.account_locked_at + timedelta(days=1)
        flash('Account locked successfully.', 'success')
    db.session.commit()
    return redirect(url_for('auth.account_manager'))

@auth.route('/delete_account/<int:account_id>')
@login_required
def delete_account(account_id):
    account = Account.query.get_or_404(account_id)
    db.session.delete(account)
    db.session.commit()
    flash('Account deleted successfully.', 'success')
    return redirect(url_for('auth.account_manager'))
