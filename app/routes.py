from app import app
from app.models import User
from flask import Flask, render_template, redirect, url_for, flash, session

@app.route('/')
def index():
    user = User("Matthew", "Deedle")
    return render_template('index.html', user=user)

@app.route('/chat')
def chat():
    user = User("Matthew", "Deedle") 
    return render_template('chat.html', user=user)

@app.route('/compose')
def compose():
    user = User("Matthew", "Deedle")
    return render_template('compose.html', user=user)

