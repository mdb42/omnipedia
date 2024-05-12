from app import app
from flask import render_template

##########################################################################################

@app.route('/library/mathematics')
def mathematics():
    return render_template('/library/ma-mathematics/mathematics.html')

@app.route('/library/mathematics/arithmetic')
def mathematics_1():
    return render_template('/library/ma-mathematics/1-arithmetic/1-arithmetic.html')

@app.route('/library/mathematics/introductory-algebra')
def mathematics_2():
    return render_template('/library/ma-mathematics/2-introductory-algebra/2-introductory-algebra.html')

@app.route('/library/mathematics/intermediate-algebra')
def mathematics_3():
    return render_template('/library/ma-mathematics/3-intermediate-algebra/3-intermediate-algebra.html')

@app.route('/library/mathematics/advanced-algebra')
def mathematics_4():
    return render_template('/library/ma-mathematics/4-advanced-algebra/4-advanced-algebra.html')

@app.route('/library/mathematics/trigonometry')
def mathematics_5():
    return render_template('/library/ma-mathematics/5-trigonometry/5-trigonometry.html')

@app.route('/library/mathematics/calculus-i')
def mathematics_6():
    return render_template('/library/ma-mathematics/6-calculus-i/6-calculus-i.html')

@app.route('/library/mathematics/calculus-ii')
def mathematics_7():
    return render_template('/library/ma-mathematics/7-calculus-ii/7-calculus-ii.html')

@app.route('/library/mathematics/multivariate-calculus')
def mathematics_8():
    return render_template('/library/ma-mathematics/8-multivariate-calculus/8-multivariate-calculus.html')

@app.route('/library/mathematics/geometry')
def mathematics_9():
    return render_template('/library/ma-mathematics/9-geometry/9-geometry.html')

@app.route('/library/mathematics/probability-and-statistics')
def mathematics_10():
    return render_template('/library/ma-mathematics/10-probability-and-statistics/10-probability-and-statistics.html')

@app.route('/library/mathematics/linear-algebra')
def mathematics_11():
    return render_template('/library/ma-mathematics/11-linear-algebra/11-linear-algebra.html')

@app.route('/library/mathematics/other-math-topics')
def mathematics_12():
    return render_template('/library/ma-mathematics/12-other-math-topics/12-other-math-topics.html')

##########################################################################################











