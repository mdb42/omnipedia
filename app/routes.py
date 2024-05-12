from app import app
from app.models import User
from flask import Flask, render_template, redirect, url_for, flash, session, request

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/roadmap')
def roadmap():
    return render_template('/roadmap.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

##########################################################################################

@app.route('/simulation')
def simulation():
    return render_template('/simulation.html')

@app.route('/blog')
def blog():
    return render_template('/library/blog/blog.html')

@app.route('/gallery')
def gallery():
    return render_template('/gallery/gallery.html')

@app.route('/library')
def library():
    return render_template('/library/library.html')

##########################################################################################


@app.route('/gallery/logos')
def gallery_logos():
    return render_template('gallery/logos/logos.html')

@app.route('/gallery/pathos')
def gallery_pathos():
    return render_template('gallery/pathos/pathos.html')

@app.route('/gallery/ethos')
def gallery_ethos():
    return render_template('gallery/ethos/ethos.html')

@app.route('/gallery/mythos')
def gallery_mythos():
    return render_template('gallery/mythos/mythos.html')


##########################################################################################
