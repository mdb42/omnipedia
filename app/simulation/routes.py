from . import simulation
from flask import render_template


@simulation.route('/simulation')
def simulation_index():
    return render_template('/simulation/simulation.html')

