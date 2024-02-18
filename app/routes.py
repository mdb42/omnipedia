from app import app
from app.models import User
from flask import Flask, render_template, redirect, url_for, flash, session, request

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/roadmap')
def roadmap():
    return render_template('/roadmap.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

##########################################################################################

@app.route('/blog')
def blog():
    return render_template('/blog/blog.html')

@app.route('/gallery')
def gallery():
    return render_template('/gallery/gallery.html')

@app.route('/library')
def library():
    return render_template('/library/library.html')

@app.route('/projects')
def projects():
    return render_template('/projects/projects.html')

##########################################################################################

@app.route('/library/language-models')
def language_models():
    return render_template('library/language-models/language-models.html')

@app.route('/library/machine-learning')
def machine_learning():
    return render_template('library/machine-learning/machine-learning.html')

@app.route('/library/mathematics')
def mathematics():
    return render_template('/library/mathematics/mathematics.html')


##########################################################################################

@app.route('/library/mathematics/arithmetic')
def mathematics_1():
    return render_template('/library/mathematics/1-arithmetic/1-arithmetic.html')

@app.route('/library/mathematics/introductory-algebra')
def mathematics_2():
    return render_template('/library/mathematics/2-introductory-algebra/2-introductory-algebra.html')

@app.route('/library/mathematics/intermediate-algebra')
def mathematics_3():
    return render_template('/library/mathematics/3-intermediate-algebra/3-intermediate-algebra.html')

@app.route('/library/mathematics/advanced-algebra')
def mathematics_4():
    return render_template('/library/mathematics/4-advanced-algebra/4-advanced-algebra.html')

@app.route('/library/mathematics/trigonometry')
def mathematics_5():
    return render_template('/library/mathematics/5-trigonometry/5-trigonometry.html')

@app.route('/library/mathematics/calculus-i')
def mathematics_6():
    return render_template('/library/mathematics/6-calculus-i/6-calculus-i.html')

@app.route('/library/mathematics/calculus-ii')
def mathematics_7():
    return render_template('/library/mathematics/7-calculus-ii/7-calculus-ii.html')

@app.route('/library/mathematics/multivariate-calculus')
def mathematics_8():
    return render_template('/library/mathematics/8-multivariate-calculus/8-multivariate-calculus.html')

@app.route('/library/mathematics/geometry')
def mathematics_9():
    return render_template('/library/mathematics/9-geometry/9-geometry.html')

@app.route('/library/mathematics/probability-and-statistics')
def mathematics_10():
    return render_template('/library/mathematics/10-probability-and-statistics/10-probability-and-statistics.html')

@app.route('/library/mathematics/linear-algebra')
def mathematics_11():
    return render_template('/library/mathematics/11-linear-algebra/11-linear-algebra.html')

@app.route('/library/mathematics/other-math-topics')
def mathematics_12():
    return render_template('/library/mathematics/12-other-math-topics/12-other-math-topics.html')

##########################################################################################



@app.route('/gallery/logos')
def gallery_logos():
    return render_template('gallery/logos/logos.html')

@app.route('/gallery/pathos')
def gallery_pathos():
    return render_template('gallery/pathos/pathos.html')

@app.route('/gallery/ethos')
def gallery_ethos():
    return render_template('gallery/ethos/ethos.html')

@app.route('/gallery/mythos')
def gallery_mythos():
    return render_template('gallery/mythos/mythos.html')
















