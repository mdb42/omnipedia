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

@gallery.route('/gallery/naysayer')
def naysayer():
    return render_template('gallery/naysayer/naysayer.html')

@gallery.route('/gallery/sesquipedalian')
def sesquipedalian():
    return render_template('gallery/sesquipedalian/sesquipedalian.html')


@gallery.route('/gallery/config_profiles')
def config_profiles():
    return render_template('gallery/config_profiles.html')

@gallery.route('/gallery/task_instructions')
def task_instructions():
    return render_template('gallery/task_instructions.html')

@gallery.route('/gallery/example_archive')
def example_archive():
    return render_template('gallery/example_archive.html')

@gallery.route('/gallery/data_preprocessing')
def data_preprocessing():
    return render_template('gallery/data_preprocessing.html')

@gallery.route('/gallery/synthetic_data')
def synthetic_data():
    return render_template('gallery/synthetic_data.html')

@gallery.route('/gallery/prompt_generator')
def prompt_generator():
    return render_template('gallery/prompt_generator.html')

@gallery.route('/gallery/rlhf')
def rlhf():
    return render_template('gallery/rlhf/rlhf.html')

@gallery.route('/gallery/chat')
def chat():
    return render_template('gallery/chat/chat.html')



