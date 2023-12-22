from app import app
from app.models import User
from flask import Flask, render_template, redirect, url_for, flash, session

@app.route('/')
def index():
    return render_template('index.html')
@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/about')
def about():
    return render_template('about.html')


#   Academics
@app.route('/academics')
def academics():
    return render_template('academics/academics.html')


@app.route('/academics/algorithms-data-structures')
def algorithms_data_structures():
    return render_template('academics/algorithms-data-structures/contents.html')


##########################################################################################

@app.route('/academics/algorithms-data-structures/1-design-and-analysis-of-algorithms')
def algorithms_data_structures_1():
    return render_template('academics/algorithms-data-structures/1-design-and-analysis-of-algorithms.html')

@app.route('/academics/algorithms-data-structures/2-asymptotic-notations')
def algorithms_data_structures_2():
    return render_template('academics/algorithms-data-structures/2-asymptotic-notations.html')

@app.route('/academics/algorithms-data-structures/3-divide-and-conquer')
def algorithms_data_structures_3():
    return render_template('academics/algorithms-data-structures/3-divide-and-conquer.html')

@app.route('/academics/algorithms-data-structures/4-quicksort')
def algorithms_data_structures_4():
    return render_template('academics/algorithms-data-structures/4-quicksort.html')

@app.route('/academics/algorithms-data-structures/exercises')
def algorithms_data_structures_5():
    return render_template('academics/algorithms-data-structures/exercises.html')













