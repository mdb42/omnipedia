from . import gallery
from flask import render_template

@gallery.route('/gallery')
def gallery_index():
    return render_template('/gallery/gallery.html')

@gallery.route('/gallery/logos')
def logos():
    return render_template('gallery/logos/logos.html')

@gallery.route('/gallery/pathos')
def pathos():
    return render_template('gallery/pathos/pathos.html')

@gallery.route('/gallery/ethos')
def ethos():
    return render_template('gallery/ethos/ethos.html')

@gallery.route('/gallery/mythos')
def mythos():
    return render_template('gallery/mythos/mythos.html')

