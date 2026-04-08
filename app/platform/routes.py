from . import platform
from flask import render_template
from flask_login import login_required

@platform.route('/platform')
@login_required
def platform_index():
    return render_template('/platform/platform.html')