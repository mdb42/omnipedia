from wtforms import StringField, SubmitField, PasswordField, SelectField
from flask_wtf import FlaskForm
from wtforms.validators import DataRequired, Email, EqualTo, ValidationError, Length, Regexp

class MessageForm(FlaskForm):
    input_text = StringField("Your message:")
    submit = SubmitField("Submit")

class RegistrationForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    username = StringField('Username', validators=[
        DataRequired(),
        Length(min=3, max=27, message="Username must be between 3 and 27 characters long"),
        Regexp('^[A-Za-z0-9]+$', message="Username can only contain alphanumeric characters")
    ])
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=8, message="Password must be at least 8 characters long"),
        Regexp('(?=.*[A-Z])', message="Password must contain at least one uppercase letter"),
        Regexp('(?=.*[a-z])', message="Password must contain at least one lowercase letter"),
        Regexp('(?=.*[0-9])', message="Password must contain at least one digit"),
        Regexp('(?=.*[!@#$%^&*])', message="Password must contain at least one special character: !@#$%^&*")
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(),
        Length(min=8, message="Password must be at least 8 characters long"),
        EqualTo('password', message="Passwords must match")
    ])

    openai_api_key = PasswordField('OpenAI API Key', validators=[DataRequired()])
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    username = StringField("Name:")
    password = PasswordField("Password:")
    submit = SubmitField("Login")
