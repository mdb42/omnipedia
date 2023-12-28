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

@app.route('/about/roadmap')
def roadmap():
    return render_template('/about/roadmap.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

##########################################################################################

#   Library
@app.route('/library')
def library():
    return render_template('library.html')

##########################################################################################

@app.route('/library/machine-learning')
def machine_learning():
    return render_template('library/machine-learning/contents.html')

@app.route('/library/machine-learning/1-1-1-1-beginners-guide-to-algorithms')
def machine_learning_1_1_1_1():
    return render_template('library/machine-learning/1-1-1-1-beginners-guide-to-algorithms.html')

@app.route('/library/machine-learning/1-1-1-2-evolution-of-algorithms')
def machine_learning_1_1_1_2():
    return render_template('library/machine-learning/1-1-1-2-evolution-of-algorithms.html')

@app.route('/library/machine-learning/1-1-1-3-measuring-complexity')
def machine_learning_1_1_1_3():
    return render_template('library/machine-learning/1-1-1-3-measuring-complexity.html')

@app.route('/library/machine-learning/1-1-1-4-complexitys-impact')
def machine_learning_1_1_1_4():
    return render_template('library/machine-learning/1-1-1-4-complexitys-impact.html')

@app.route('/library/machine-learning/1-1-2-1-types-of-loss-functions')
def machine_learning_1_1_2_1():
    return render_template('library/machine-learning/1-1-2-1-types-of-loss-functions.html')

@app.route('/library/machine-learning/1-1-2-2-properties-and-implications')
def machine_learning_1_1_2_2():
    return render_template('library/machine-learning/1-1-2-2-properties-and-implications.html')

@app.route('/library/machine-learning/1-1-2-3-gradient-descent')
def machine_learning_1_1_2_3():
    return render_template('library/machine-learning/1-1-2-3-gradient-descent.html')

@app.route('/library/machine-learning/1-1-2-4-variants-of-gradient-descent')
def machine_learning_1_1_2_4():
    return render_template('library/machine-learning/1-1-2-4-variants-of-gradient-descent.html')

@app.route('/library/machine-learning/1-1-2-5-understanding-polynomial-features')
def machine_learning_1_1_2_5():
    return render_template('library/machine-learning/1-1-2-5-understanding-polynomial-features.html')

@app.route('/library/machine-learning/1-1-2-6-practical-considerations')
def machine_learning_1_1_2_6():
    return render_template('library/machine-learning/1-1-2-6-practical-considerations.html')

@app.route('/library/machine-learning/1-1-2-7-ridge-regression-l2-regularization')
def machine_learning_1_1_2_7():
    return render_template('library/machine-learning/1-1-2-7-ridge-regression-l2-regularization.html')

@app.route('/library/machine-learning/1-1-2-8-lasso-regression-l1-regularization')
def machine_learning_1_1_2_8():
    return render_template('library/machine-learning/1-1-2-8-lasso-regression-l1-regularization.html')

@app.route('/library/machine-learning/1-1-2-9-elastic-net-and-other-variants')
def machine_learning_1_1_2_9():
    return render_template('library/machine-learning/1-1-2-9-elastic-net-and-other-variants.html')

@app.route('/library/machine-learning/1-1-2-10-mathematical-insights')
def machine_learning_1_1_2_10():
    return render_template('library/machine-learning/1-1-2-10-mathematical-insights.html')

@app.route('/library/machine-learning/1-1-2-11-real-world-case-studies')
def machine_learning_1_1_2_11():
    return render_template('library/machine-learning/1-1-2-11-real-world-case-studies.html')

##########################################################################################

@app.route('/library/psychology-of-learning')
def psychology_of_learning():
    return render_template('library/psychology-of-learning/contents.html')

##########################################################################################

@app.route('/library/classical-mythology')
def classical_mythology():
    return render_template('library/classical-mythology/contents.html')

##########################################################################################

@app.route('/library/mathematics')
def mathematics():
    return render_template('library/mathematics/contents.html')

@app.route('/library/arithmetic')
def mathematics_1():
    return render_template('library/mathematics/1-arithmetic.html')

@app.route('/library/introductory-algebra')
def mathematics_2():
    return render_template('library/mathematics/2-introductory-algebra.html')

@app.route('/library/intermediate-algebra')
def mathematics_3():
    return render_template('library/mathematics/3-intermediate-algebra.html')

@app.route('/library/advanced-algebra')
def mathematics_4():
    return render_template('library/mathematics/4-advanced-algebra.html')

@app.route('/library/trigonometry')
def mathematics_5():
    return render_template('library/mathematics/5-trigonometry.html')

@app.route('/library/calculus-1')
def mathematics_6():
    return render_template('library/mathematics/6-calculus-1.html')

@app.route('/library/calculus-2')
def mathematics_7():
    return render_template('library/mathematics/7-calculus-2.html')

@app.route('/library/multivariate-calculus')
def mathematics_8():
    return render_template('library/mathematics/8-multivariate-calculus.html')

@app.route('/library/geometry')
def mathematics_9():
    return render_template('library/mathematics/9-geometry.html')

@app.route('/library/probability-and-statistics')
def mathematics_10():
    return render_template('library/mathematics/10-probability-and-statistics.html')

@app.route('/library/linear-algebra')
def mathematics_11():
    return render_template('library/mathematics/11-linear-algebra.html')

@app.route('/library/other-math-topics')
def mathematics_12():
    return render_template('library/mathematics/12-other-math-topics.html')

##########################################################################################





##########################################################################################

#   Projects
@app.route('/projects')
def projects():
    return render_template('projects.html')
@app.route('/projects/simulation')
def simulation():
    return render_template('projects/simulation.html')
@app.route('/projects/prompt-engineering')
def prompt_engineering():
    return render_template('projects/prompt-engineering.html')














