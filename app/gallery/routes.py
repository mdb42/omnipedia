from . import gallery
from flask import render_template
from flask_login import login_required

@gallery.route('/gallery')
@login_required
def gallery_index():
    return render_template('/gallery/gallery.html')

@gallery.route('/gallery/logos')
@login_required
def logos():
    return render_template('gallery/logos/logos.html')

@gallery.route('/gallery/pathos')
@login_required
def pathos():
    return render_template('gallery/pathos/pathos.html')

@gallery.route('/gallery/ethos')
@login_required
def ethos():
    return render_template('gallery/ethos/ethos.html')

@gallery.route('/gallery/mythos')
@login_required
def mythos():
    return render_template('gallery/mythos/mythos.html')

@gallery.route('/gallery/naysayer')
@login_required
def naysayer():
    return render_template('gallery/naysayer/naysayer.html')

@gallery.route('/gallery/sesquipedalian')
@login_required
def sesquipedalian():
    return render_template('gallery/sesquipedalian/sesquipedalian.html')





