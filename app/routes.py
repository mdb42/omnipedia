from app import app
from app.models import User
from flask import Flask, render_template, redirect, url_for, flash, session, request

@app.route('/')
def index():
    host = request.headers.get('Host')
    if host == 'gptbuilder.blog':
        # Handle request for gptbuilder.blog
        return render_template('/blog/blog.html')
    else:
        # Handle request for omnipedia.tech or other domains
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

##########################################################################################

#   Library
@app.route('/library')
def library():
    return render_template('/library/library.html')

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




##########################################################################################

@app.route('/mathematics')
def mathematics():
    return render_template('/mathematics/mathematics.html')

@app.route('/mathematics/schedule')
def mathematics_schedule():
    return render_template('/mathematics/schedule.html')

@app.route('/mathematics/tools')
def mathematics_tools():
    return render_template('/mathematics/tools.html')

@app.route('/mathematics/resources')
def mathematics_resources():
    return render_template('/mathematics/resources/resources.html')

@app.route('/mathematics/arithmetic')
def mathematics_1():
    return render_template('/mathematics/resources/1-arithmetic/1-arithmetic.html')

@app.route('/mathematics/introductory-algebra')
def mathematics_2():
    return render_template('/mathematics/resources/2-introductory-algebra/2-introductory-algebra.html')

@app.route('/mathematics/intermediate-algebra')
def mathematics_3():
    return render_template('/mathematics/resources/3-intermediate-algebra/3-intermediate-algebra.html')

@app.route('/mathematics/advanced-algebra')
def mathematics_4():
    return render_template('/mathematics/resources/4-advanced-algebra/4-advanced-algebra.html')

@app.route('/mathematics/trigonometry')
def mathematics_5():
    return render_template('/mathematics/resources/5-trigonometry/5-trigonometry.html')

@app.route('/mathematics/calculus-i')
def mathematics_6():
    return render_template('/mathematics/resources/6-calculus-i/6-calculus-i.html')

@app.route('/mathematics/calculus-ii')
def mathematics_7():
    return render_template('/mathematics/resources/7-calculus-ii/7-calculus-ii.html')

@app.route('/mathematics/multivariate-calculus')
def mathematics_8():
    return render_template('/mathematics/resources/8-multivariate-calculus/8-multivariate-calculus.html')

@app.route('/mathematics/geometry')
def mathematics_9():
    return render_template('/mathematics/resources/9-geometry/9-geometry.html')

@app.route('/mathematics/probability-and-statistics')
def mathematics_10():
    return render_template('/mathematics/resources/10-probability-and-statistics/10-probability-and-statistics.html')

@app.route('/mathematics/linear-algebra')
def mathematics_11():
    return render_template('/mathematics/resources/11-linear-algebra/11-linear-algebra.html')

@app.route('/mathematics/other-math-topics')
def mathematics_12():
    return render_template('/mathematics/resources/12-other-math-topics/12-other-math-topics.html')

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
















