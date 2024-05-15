from app import app
from flask import render_template


@app.route('/simulation')
def simulation_index():
    return render_template('/simulation/simulation.html')

