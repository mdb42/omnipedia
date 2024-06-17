from . import platform
from flask import render_template
from flask_login import login_required

@platform.route('/platform')
@login_required
def platform_index():
    return render_template('/platform/platform.html')

@platform.route('/platform/config_profiles')
@login_required
def config_profiles():
    return render_template('platform/config_profiles.html')

@platform.route('/platform/task_instructions')
@login_required
def task_instructions():
    return render_template('platform/task_instructions.html')

@platform.route('/platform/example_archive')
@login_required
def example_archive():
    return render_template('platform/example_archive.html')

@platform.route('/platform/data_preprocessing')
@login_required
def data_preprocessing():
    return render_template('platform/data_preprocessing.html')

@platform.route('/platform/synthetic_data')
@login_required
def synthetic_data():
    return render_template('platform/synthetic_data.html')

@platform.route('/platform/prompt_generator')
@login_required
def prompt_generator():
    return render_template('platform/prompt_generator.html')

@platform.route('/platform/rlhf')
@login_required
def rlhf():
    return render_template('platform/rlhf.html')

@platform.route('/platform/chat')
@login_required
def chat():
    return render_template('platform/chat.html')

@platform.route('/platform/visualizations')
@login_required
def visualizations():
    return render_template('platform/visualizations.html')


