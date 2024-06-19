from . import simulation
from flask import render_template
from flask_login import login_required


@simulation.route('/simulation')
@login_required
def simulation_index():
    return render_template('/simulation/simulation.html')

@simulation.route('/simulation/cybercat')
@login_required
def cybercat():
    return render_template('/simulation/cybercat.html')

@simulation.route('/simulation/artificial_life')
@login_required
def artificial_life():
    return render_template('/simulation/artificial_life.html')

@simulation.route('/simulation/ai_village')
@login_required
def ai_village():
    return render_template('/simulation/ai_village.html')

@simulation.route('/simulation/chess_match')
@login_required
def chess_match():
    return render_template('/simulation/chess_match.html')

@simulation.route('/simulation/text_adventure')
@login_required
def text_adventure():
    return render_template('/simulation/text_adventure.html')

@simulation.route('/simulation/ttrpg_campaign')
@login_required
def ttrpg_campaign():
    return render_template('/simulation/ttrpg_campaign.html')

@simulation.route('/simulation/virtual_classroom')
@login_required
def virtual_classroom():
    return render_template('/simulation/virtual_classroom.html')

@simulation.route('/simulation/web_sim')
@login_required
def web_sim():
    return render_template('/simulation/web_sim.html')

@simulation.route('/simulation/writers_room')
@login_required
def writers_room():
    return render_template('/simulation/writers_room.html')

