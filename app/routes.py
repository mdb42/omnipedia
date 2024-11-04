import os
from app import app
from flask import render_template, session, redirect, request, url_for, send_file, abort
from sqlalchemy.exc import OperationalError
from io import BytesIO
import requests
from flask import render_template, abort
import requests
from bs4 import BeautifulSoup

# Load relevant environment variables
IMAGES_BLOB_SAS_URL = os.getenv('APPSETTING_IMAGES_BLOB_SAS_URL')
ARTICLES_BLOB_SAS_URL = os.getenv('APPSETTING_ARTICLES_BLOB_SAS_URL')

@app.route('/test')
def test():
    return render_template('test.html')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/image/<filename>')
def get_image(filename):
    try:
        # Construct the full URL for the image
        blob_url = f"{IMAGES_BLOB_SAS_URL.split('?')[0]}/{filename}?{IMAGES_BLOB_SAS_URL.split('?')[1]}"
        
        # Fetch the image from Azure Blob Storage
        response = requests.get(blob_url)
        if response.status_code != 200:
            return abort(response.status_code)
        
        # Return the image as a response
        return send_file(BytesIO(response.content), mimetype='image/jpeg')
    except Exception as ex:
        print(f"Exception: {ex}")
        return abort(500)

@app.route('/system_manager')
def system_manager():
    return render_template('system_manager.html')

@app.route('/privacy')
def privacy():
    return render_template('privacy.html')

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')

@app.errorhandler(OperationalError)
def connection_error(error):
    print(f"Connection error: {error}")
    return render_template('connection_error.html')

@app.route('/toggle_theme')
def toggle_theme():
    current_theme = session.get('theme', 'light')
    session['theme'] = 'dark' if current_theme == 'light' else 'light'
    return redirect(request.referrer or url_for('index'))

@app.route('/gallery_roadmap')
def gallery_roadmap():
    return render_template('gallery_roadmap.html')

@app.route('/library_roadmap')
def library_roadmap():
    return render_template('library_roadmap.html')

@app.route('/simulation_roadmap')
def simulation_roadmap():
    return render_template('simulation_roadmap.html')

@app.route('/tos')
def tos():
    return render_template('tos.html')

# Temporary hard-coded route for mathematics notes
# Homepages for mathematics notes
@app.route('/mathematics')
def mathematics():
    return render_template('mathematics/mathematics.html')

@app.route('/abstract_algebra')
def abstract_algebra():
    return render_template('mathematics/abstract-algebra/abstract-algebra.html')

# Units for abstract algebra
@app.route('/abstract_algebra/unit_1_arithmetic_revisited')
def unit_1_arithmetic_revisited():
    return render_template('mathematics/abstract-algebra/1-arithmetic-revisited/unit-1.html')

@app.route('/abstract_algebra/unit_2_congruence_and_modular_arithmetic')
def unit_2_congruence_and_modular_arithmetic():
    return render_template('mathematics/abstract-algebra/2-congruence-and-modular-arithmetic/unit-2.html')

@app.route('/abstract_algebra/unit_3_rings')
def unit_3_rings():
    return render_template('mathematics/abstract-algebra/3-rings/unit-3.html')

# Lessons for Abstract Algebra
# Unit 1: Arithmetic Revisited
@app.route('/abstract_algebra/1_1_the_division_algorithm')
def lesson_1_1():
    return render_template('mathematics/abstract-algebra/1-arithmetic-revisited/1-1-the-division-algorithm/lesson-1-1.html')

@app.route('/abstract_algebra/1_2_divisibility')
def lesson_1_2():
    return render_template('mathematics/abstract-algebra/1-arithmetic-revisited/1-2-divisibility/lesson-1-2.html')

@app.route('/abstract_algebra/1_3_primes_and_unique_factorizations')
def lesson_1_3():
    return render_template('mathematics/abstract-algebra/1-arithmetic-revisited/1-3-primes-and-unique-factorizations/lesson-1-3.html')

# Unit 2: Congruence and Modular Arithmetic
@app.route('/abstract_algebra/2_1_congruence_and_congruence_classes')
def lesson_2_1():
    return render_template('mathematics/abstract-algebra/2-congruence-and-modular-arithmetic/2-1-congruence-and-congruence-classes/lesson-2-1.html')

@app.route('/abstract_algebra/2_2_modular_arithmetic')
def lesson_2_2():
    return render_template('mathematics/abstract-algebra/2-congruence-and-modular-arithmetic/2-2-modular-arithmetic/lesson-2-2.html')

@app.route('/abstract_algebra/2_3_modular_arithmetic_in_prime_and_composite_rings')
def lesson_2_3():
    return render_template('mathematics/abstract-algebra/2-congruence-and-modular-arithmetic/2-3-modular-arithmetic-in-prime-and-composite-rings/lesson-2-3.html')

# Unit 3: Rings
@app.route('/abstract_algebra/3_1_definition_and_examples_of_rings')
def lesson_3_1():
    return render_template('mathematics/abstract-algebra/3-rings/3-1-definition-and-examples-of-rings/lesson-3-1.html')

@app.route('/abstract_algebra/3_2_basic_properties_of_rings')
def lesson_3_2():
    return render_template('mathematics/abstract-algebra/3-rings/3-2-basic-properties-of-rings/lesson-3-2.html')

@app.route('/abstract_algebra/3_3_isomorphisms_and_homomorphisms')
def lesson_3_3():
    return render_template('mathematics/abstract-algebra/3-rings/3-3-isomorphisms-and-homomorphisms/lesson-3-3.html')

# Unit 4: Arithmetic in Polynomials
@app.route('/abstract_algebra/4_1_polynomial_arithmetic_and_the_division_algorithm')
def lesson_4_1():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-1-polynomial-arithmetic-and-the-division-algorithm/lesson-4-1.html')

@app.route('/abstract_algebra/4_2_divisibility_in_polynomials')
def lesson_4_2():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-2-divisibility-in-polynomials/lesson-4-2.html')

@app.route('/abstract_algebra/4_3_irreducibles_and_unique_factorization')
def lesson_4_3():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-3-irreducibles-and-unique-factorization/lesson-4-3.html')

@app.route('/abstract_algebra/4_4_polynomial_functions_roots_and_reducibility')
def lesson_4_4():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-4-polynomial-functions-roots-and-reducibility/lesson-4-4.html')

@app.route('/abstract_algebra/4_5_irreducibility_in_polynomials_with_rational_coefficients')
def lesson_4_5():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-5-irreducibility-in-polynomials-with-rational-coefficients/lesson-4-5.html')

@app.route('/abstract_algebra/4_6_irreducibility_in_polynomials_with_real_and_complex_coefficients')
def lesson_4_6():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-6-irreducibility-in-polynomials-with-real-and-complex-coefficients/lesson-4-6.html')

# Unit 5: Congruence in Polynomials and Congruence Class Arithmetic

@app.route('/abstract_algebra/5_1_congruence_in_polynomials_and_congruence_classes')
def lesson_5_1():
    return render_template('mathematics/abstract-algebra/5-congruence-in-polynomials-and-congruence-class-arithmetic/5-1-congruence-in-polynomials-and-congruence-classes/lesson-5-1.html')

@app.route('/abstract_algebra/5_2_congruence_class_arithmetic')
def lesson_5_2():
    return render_template('mathematics/abstract-algebra/5-congruence-in-polynomials-and-congruence-class-arithmetic/5-2-congruence-class-arithmetic/lesson-5-2.html')

@app.route('/abstract_algebra/5_3_structure_of_modular_arithmetic_with_irreducible_modulus')
def lesson_5_3():
    return render_template('mathematics/abstract-algebra/5-congruence-in-polynomials-and-congruence-class-arithmetic/5-3-structure-of-modular-arithmetic-with-irreducible-modulus/lesson-5-3.html')

# Unit 6: Ideals and Quotient Rings
@app.route('/abstract_algebra/6_1_ideals_and_congruence')
def lesson_6_1():
    return render_template('mathematics/abstract-algebra/6-ideals-and-quotient-rings/6-1-ideals-and-congruence/lesson-6-1.html')

@app.route('/abstract_algebra/6_2_quotient_rings_and_homomorphisms')
def lesson_6_2():
    return render_template('mathematics/abstract-algebra/6-ideals-and-quotient-rings/6-2-quotient-rings-and-homomorphisms/lesson-6-2.html')

@app.route('/abstract_algebra/6_3_structure_of_R_mod_I_when_I_is_prime_or_maximal')
def lesson_6_3():
    return render_template('mathematics/abstract-algebra/6-ideals-and-quotient-rings/6-3-structure-of-R-mod-I-when-I-is-prime-or-maximal/lesson-6-3.html')

# Exercises for Abstract Algebra Lessons
# Unit 1: Arithmetic Revisited
@app.route('/abstract_algebra/exercises_1_1')
def exercises_1_1():
    return render_template('mathematics/abstract-algebra/1-arithmetic-revisited/1-1-the-division-algorithm/exercises-1-1.html')

@app.route('/abstract_algebra/exercises_1_2')
def exercises_1_2():
    return render_template('mathematics/abstract-algebra/1-arithmetic-revisited/1-2-divisibility/exercises-1-2.html')

@app.route('/abstract_algebra/exercises_1_3')
def exercises_1_3():
    return render_template('mathematics/abstract-algebra/1-arithmetic-revisited/1-3-primes-and-unique-factorizations/exercises-1-3.html')

# Unit 2: Congruence and Modular Arithmetic
@app.route('/abstract_algebra/exercises_2_1')
def exercises_2_1():
    return render_template('mathematics/abstract-algebra/2-congruence-and-modular-arithmetic/2-1-congruence-and-congruence-classes/exercises-2-1.html')

@app.route('/abstract_algebra/exercises_2_2')
def exercises_2_2():
    return render_template('mathematics/abstract-algebra/2-congruence-and-modular-arithmetic/2-2-modular-arithmetic/exercises-2-2.html')

@app.route('/abstract_algebra/exercises_2_3')
def exercises_2_3():
    return render_template('mathematics/abstract-algebra/2-congruence-and-modular-arithmetic/2-3-modular-arithmetic-in-prime-and-composite-rings/exercises-2-3.html')

# Unit 3: Rings
@app.route('/abstract_algebra/exercises_3_1')
def exercises_3_1():
    return render_template('mathematics/abstract-algebra/3-rings/3-1-definition-and-examples-of-rings/exercises-3-1.html')

@app.route('/abstract_algebra/exercises_3_2')
def exercises_3_2():
    return render_template('mathematics/abstract-algebra/3-rings/3-2-basic-properties-of-rings/exercises-3-2.html')

@app.route('/abstract_algebra/exercises_3_3')
def exercises_3_3():
    return render_template('mathematics/abstract-algebra/3-rings/3-3-isomorphisms-and-homomorphisms/exercises-3-3.html')

@app.route('/abstract_algebra/exercises_4_1')
def exercises_4_1():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-1-polynomial-arithmetic-and-the-division-algorithm/exercises-4-1.html')

@app.route('/abstract_algebra/exercises_4_2')
def exercises_4_2():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-2-divisibility-in-polynomials/exercises-4-2.html')

@app.route('/abstract_algebra/exercises_4_3')
def exercises_4_3():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-3-irreducibles-and-unique-factorization/exercises-4-3.html')

@app.route('/abstract_algebra/exercises_4_4')
def exercises_4_4():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-4-polynomial-functions-roots-and-reducibility/exercises-4-4.html')

@app.route('/abstract_algebra/exercises_4_5')
def exercises_4_5():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-5-irreducibility-in-polynomials-with-rational-coefficients/exercises-4-5.html')

@app.route('/abstract_algebra/exercises_4_6')
def exercises_4_6():
    return render_template('mathematics/abstract-algebra/4-arithmetic-in-polynomials/4-6-irreducibility-in-polynomials-with-real-and-complex-coefficients/exercises-4-6.html')

@app.route('/abstract_algebra/exercises_5_1')
def exercises_5_1():
    return render_template('mathematics/abstract-algebra/5-congruence-in-polynomials-and-congruence-class-arithmetic/5-1-congruence-in-polynomials-and-congruence-classes/exercises-5-1.html')

@app.route('/abstract_algebra/exercises_5_2')
def exercises_5_2():
    return render_template('mathematics/abstract-algebra/5-congruence-in-polynomials-and-congruence-class-arithmetic/5-2-congruence-class-arithmetic/exercises-5-2.html')

@app.route('/abstract_algebra/exercises_5_3')
def exercises_5_3():
    return render_template('mathematics/abstract-algebra/5-congruence-in-polynomials-and-congruence-class-arithmetic/5-3-structure-of-modular-arithmetic-with-irreducible-modulus/exercises-5-3.html')

@app.route('/abstract_algebra/exercises_6_1')
def exercises_6_1():
    return render_template('mathematics/abstract-algebra/6-ideals-and-quotient-rings/6-1-ideals-and-congruence/exercises-6-1.html')

@app.route('/abstract_algebra/exercises_6_2')
def exercises_6_2():
    return render_template('mathematics/abstract-algebra/6-ideals-and-quotient-rings/6-2-quotient-rings-and-homomorphisms/exercises-6-2.html')

@app.route('/abstract_algebra/exercises_6_3')
def exercises_6_3():
    return render_template('mathematics/abstract-algebra/6-ideals-and-quotient-rings/6-3-structure-of-R-mod-I-when-I-is-prime-or-maximal/exercises-6-3.html')

# Session Notes for Abstract Algebra
@app.route('/abstract_algebra/notes_w1d1')
def notes_1():
    return render_template('mathematics/abstract-algebra/notes/notes-1.html')

@app.route('/abstract_algebra/notes_w1d2')
def notes_2():
    return render_template('mathematics/abstract-algebra/notes/notes-2.html')

@app.route('/abstract_algebra/notes_w1d3')
def notes_3():
    return render_template('mathematics/abstract-algebra/notes/notes-3.html')

@app.route('/abstract_algebra/notes_w2d1')
def notes_4():
    return render_template('mathematics/abstract-algebra/notes/notes-4.html')

@app.route('/abstract_algebra/notes_w2d2')
def notes_5():
    return render_template('mathematics/abstract-algebra/notes/notes-5.html')

@app.route('/abstract_algebra/notes_w2d3')
def notes_6():
    return render_template('mathematics/abstract-algebra/notes/notes-6.html')

@app.route('/abstract_algebra/notes_w3d1')
def notes_7():
    return render_template('mathematics/abstract-algebra/notes/notes-7.html')

@app.route('/abstract_algebra/notes_w3d2')
def notes_8():
    return render_template('mathematics/abstract-algebra/notes/notes-8.html')

@app.route('/abstract_algebra/notes_w4d1')
def notes_9():
    return render_template('mathematics/abstract-algebra/notes/notes-9.html')

@app.route('/abstract_algebra/notes_w4d2')
def notes_10():
    return render_template('mathematics/abstract-algebra/notes/notes-10.html')

@app.route('/abstract_algebra/notes_w4d3')
def notes_11():
    return render_template('mathematics/abstract-algebra/notes/notes-11.html')

@app.route('/abstract_algebra/notes_w5d1')
def notes_12():
    return render_template('mathematics/abstract-algebra/notes/notes-12.html')

@app.route('/abstract_algebra/notes_w5d2')
def notes_13():
    return render_template('mathematics/abstract-algebra/notes/notes-13.html')

@app.route('/abstract_algebra/notes_w5d3')
def notes_14():
    return render_template('mathematics/abstract-algebra/notes/notes-14.html')

@app.route('/abstract_algebra/notes_w6d1')
def notes_15():
    return render_template('mathematics/abstract-algebra/notes/notes-15.html')

@app.route('/abstract_algebra/notes_w6d2')
def notes_16():
    return render_template('mathematics/abstract-algebra/notes/notes-16.html')

@app.route('/abstract_algebra/notes_w6d3')
def notes_17():
    return render_template('mathematics/abstract-algebra/notes/notes-17.html')

@app.route('/abstract_algebra/notes_w7d1')
def notes_18():
    return render_template('mathematics/abstract-algebra/notes/notes-18.html')

@app.route('/abstract_algebra/notes_w7d2')
def notes_19():
    return render_template('mathematics/abstract-algebra/notes/notes-19.html')

@app.route('/abstract_algebra/notes_w7d3')
def notes_20():
    return render_template('mathematics/abstract-algebra/notes/notes-20.html')

@app.route('/abstract_algebra/notes_w8d1')
def notes_21():
    return render_template('mathematics/abstract-algebra/notes/notes-21.html')

@app.route('/abstract_algebra/notes_w8d2')
def notes_22():
    return render_template('mathematics/abstract-algebra/notes/notes-22.html')

@app.route('/abstract_algebra/notes_w9d1')
def notes_23():
    return render_template('mathematics/abstract-algebra/notes/notes-23.html')

@app.route('/abstract_algebra/notes_w9d2')
def notes_24():
    return render_template('mathematics/abstract-algebra/notes/notes-24.html')

@app.route('/abstract_algebra/notes_w9d3')
def notes_25():
    return render_template('mathematics/abstract-algebra/notes/notes-25.html')

@app.route('/abstract_algebra/notes_w10d1')
def notes_26():
    return render_template('mathematics/abstract-algebra/notes/notes-26.html')

@app.route('/abstract_algebra/notes_w10d2')
def notes_27():
    return render_template('mathematics/abstract-algebra/notes/notes-27.html')

@app.route('/abstract_algebra/notes_w10d3')
def notes_28():
    return render_template('mathematics/abstract-algebra/notes/notes-28.html')

@app.route('/abstract_algebra/notes_w11d1')
def notes_29():
    return render_template('mathematics/abstract-algebra/notes/notes-29.html')

@app.route('/abstract_algebra/notes_w11d2')
def notes_30():
    return render_template('mathematics/abstract-algebra/notes/notes-30.html')

@app.route('/abstract_algebra/notes_w11d3')
def notes_31():
    return render_template('mathematics/abstract-algebra/notes/notes-31.html')

@app.route('/abstract_algebra/notes_w12d1')
def notes_32():
    return render_template('mathematics/abstract-algebra/notes/notes-32.html')

@app.route('/abstract_algebra/notes_w12d2')
def notes_33():
    return render_template('mathematics/abstract-algebra/notes/notes-33.html')

@app.route('/abstract_algebra/notes_w12d3')
def notes_34():
    return render_template('mathematics/abstract-algebra/notes/notes-34.html')

@app.route('/abstract_algebra/notes_w13d1')
def notes_35():
    return render_template('mathematics/abstract-algebra/notes/notes-35.html')

@app.route('/abstract_algebra/notes_w13d2')
def notes_36():
    return render_template('mathematics/abstract-algebra/notes/notes-36.html')

@app.route('/abstract_algebra/notes_w13d3')
def notes_37():
    return render_template('mathematics/abstract-algebra/notes/notes-37.html')

@app.route('/abstract_algebra/notes_w14d1')
def notes_38():
    return render_template('mathematics/abstract-algebra/notes/notes-38.html')

@app.route('/abstract_algebra/notes_w14d2')
def notes_39():
    return render_template('mathematics/abstract-algebra/notes/notes-39.html')

@app.route('/abstract_algebra/notes_w14d3')
def notes_40():
    return render_template('mathematics/abstract-algebra/notes/notes-40.html')

# Skipping a week for thanksgiving break
@app.route('/abstract_algebra/notes_w16d1')
def notes_41():
    return render_template('mathematics/abstract-algebra/notes/notes-41.html')

@app.route('/abstract_algebra/notes_w16d2')
def notes_42():
    return render_template('mathematics/abstract-algebra/notes/notes-42.html')


# Assignments for Abstract Algebra
@app.route('/abstract_algebra/assignment_1')
def assignment_1():
    return render_template('mathematics/abstract-algebra/assignments/assignment-1/assignment-1.html')

@app.route('/abstract_algebra/assignment_2')
def assignment_2():
    return render_template('mathematics/abstract-algebra/assignments/assignment-2/assignment-2.html')

@app.route('/abstract_algebra/assignment_3')
def assignment_3():
    return render_template('mathematics/abstract-algebra/assignments/assignment-3/assignment-3.html')

@app.route('/abstract_algebra/assignment_4')
def assignment_4():
    return render_template('mathematics/abstract-algebra/assignments/assignment-4/assignment-4.html')

@app.route('/abstract_algebra/assignment_5')
def assignment_5():
    return render_template('mathematics/abstract-algebra/assignments/assignment-5/assignment-5.html')

@app.route('/abstract_algebra/assignment_6')
def assignment_6():
    return render_template('mathematics/abstract-algebra/assignments/assignment-6/assignment-6.html')

@app.route('/abstract_algebra/assignment_7')
def assignment_7():
    return render_template('mathematics/abstract-algebra/assignments/assignment-7/assignment-7.html')

@app.route('/abstract_algebra/assignment_8')
def assignment_8():
    return render_template('mathematics/abstract-algebra/assignments/assignment-8/assignment-8.html')

@app.route('/abstract_algebra/assignment_9')
def assignment_9():
    return render_template('mathematics/abstract-algebra/assignments/assignment-9/assignment-9.html')

@app.route('/abstract_algebra/assignment_10')
def assignment_10():
    return render_template('mathematics/abstract-algebra/assignments/assignment-10/assignment-10.html')

@app.route('/abstract_algebra/assignment_11')
def assignment_11():
    return render_template('mathematics/abstract-algebra/assignments/assignment-11/assignment-11.html')

@app.route('/abstract_algebra/assignment_12')
def assignment_12():
    return render_template('mathematics/abstract-algebra/assignments/assignment-12/assignment-12.html')

@app.route('/abstract_algebra/assignment_13')
def assignment_13():
    return render_template('mathematics/abstract-algebra/assignments/assignment-13/assignment-13.html')




@app.route('/abstract_algebra/cellular_automata')
def cellular_automata():
    return render_template('mathematics/abstract-algebra/applications/cellular-automata.html')

