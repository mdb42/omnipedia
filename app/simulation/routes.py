from . import simulation
from flask import render_template


@simulation.route('/simulation')
def simulation_index():
    return render_template('/simulation/simulation.html')

@simulation.route('/simulation/cybercat')
def simulation_cybercat():
    return render_template('/simulation/cybercat.html')

@simulation.route('/simulation/artificial_life')
def simulation_artificial_life():
    return render_template('/simulation/artificial_life.html')

