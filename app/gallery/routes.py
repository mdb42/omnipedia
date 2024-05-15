from app import app
from flask import render_template

@app.route('/gallery')
def gallery_index():
    return render_template('/gallery/gallery.html')

@app.route('/gallery/logos')
def logos():
    return render_template('gallery/logos/logos.html')

@app.route('/gallery/pathos')
def pathos():
    return render_template('gallery/pathos/pathos.html')

@app.route('/gallery/ethos')
def ethos():
    return render_template('gallery/ethos/ethos.html')

@app.route('/gallery/mythos')
def mythos():
    return render_template('gallery/mythos/mythos.html')

