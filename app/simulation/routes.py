from . import simulation
from flask import render_template
from flask_login import login_required


@simulation.route('/simulation')
@login_required
def simulation_index():
    return render_template('/simulation/simulation.html')

@simulation.route('/simulation/cybercat')
@login_required
def simulation_cybercat():
    return render_template('/simulation/cybercat.html')

@simulation.route('/simulation/artificial_life')
@login_required
def simulation_artificial_life():
    return render_template('/simulation/artificial_life.html')

