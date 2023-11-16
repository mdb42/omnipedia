<<<<<<< HEAD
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

@app.route('/academics/database-concepts')
def database_concepts():
    return render_template('academics/database-concepts/contents.html')

@app.route('/academics/internet-programming')
def internet_programming():
    return render_template('academics/internet-programming/contents.html')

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

##########################################################################################


@app.route('/academics/database-concepts/1-database-management')
def database_concepts_1():
    return render_template('academics/database-concepts/1-database-management.html')

@app.route('/academics/database-concepts/2-relational-model')
def database_concepts_2():
    return render_template('academics/database-concepts/2-relational-model.html')

@app.route('/academics/database-concepts/3-relational-algebra')
def database_concepts_3():
    return render_template('academics/database-concepts/3-relational-algebra-fundamental-operators.html')

@app.route('/academics/database-concepts/4-relational-algebra-additional-extended-operators')
def database_concepts_4():
    return render_template('academics/database-concepts/4-relational-algebra-additional-extended-operators.html')

@app.route('/academics/database-concepts/5-introduction-to-sql')
def database_concepts_5():
    return render_template('academics/database-concepts/5-introduction-to-sql.html')

@app.route('/academics/database-concepts/exercises')
def database_concepts_6():
    return render_template('academics/database-concepts/exercises.html')

##########################################################################################

@app.route('/academics/internet-programming/exercises')
def internet_programming_1():
    return render_template('academics/internet-programming/exercises.html')











=======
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

@app.route('/academics/database-concepts')
def database_concepts():
    return render_template('academics/database-concepts/contents.html')

@app.route('/academics/internet-programming')
def internet_programming():
    return render_template('academics/internet-programming/contents.html')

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

##########################################################################################


@app.route('/academics/database-concepts/1-database-management')
def database_concepts_1():
    return render_template('academics/database-concepts/1-database-management.html')

@app.route('/academics/database-concepts/2-relational-model')
def database_concepts_2():
    return render_template('academics/database-concepts/2-relational-model.html')

@app.route('/academics/database-concepts/3-relational-algebra')
def database_concepts_3():
    return render_template('academics/database-concepts/3-relational-algebra-fundamental-operators.html')

@app.route('/academics/database-concepts/4-relational-algebra-additional-extended-operators')
def database_concepts_4():
    return render_template('academics/database-concepts/4-relational-algebra-additional-extended-operators.html')

@app.route('/academics/database-concepts/5-introduction-to-sql')
def database_concepts_5():
    return render_template('academics/database-concepts/5-introduction-to-sql.html')

@app.route('/academics/database-concepts/exercises')
def database_concepts_6():
    return render_template('academics/database-concepts/exercises.html')

##########################################################################################

@app.route('/academics/internet-programming/exercises')
def internet_programming_1():
    return render_template('academics/internet-programming/exercises.html')











>>>>>>> 5321ff5a5bc27ae0e2672d9774f28967dc6b6541
