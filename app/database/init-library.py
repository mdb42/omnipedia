import os
import sys
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Add the project root directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from library.models import Base, Discipline, Module, Topic, Subtopic, Article

# Load environment variables
load_dotenv()

# Set the DB_CONNECTION_STRING
connection_string = os.environ.get('APPSETTING_DB_CONNECTION_STRING')

# Create an engine, drop everything, and create the tables anew
engine = create_engine(connection_string, echo=True)
Base.metadata.drop_all(engine, tables=[Article.__table__, Subtopic.__table__, Topic.__table__, Module.__table__, Discipline.__table__])
Base.metadata.create_all(engine)

# Create initial data
Session = sessionmaker(bind=engine)
session = Session()
try:
    connection = engine.connect()
    print("Successfully connected!")

    ############################################
    # Mathematics Discipline
    ############################################
    discipline_math = Discipline(name='Mathematics')
    session.add(discipline_math)
    # Mathematics Modules (Based on standard K-12 curriculum and beyond)
    modules_math = [
        'First Grade Math', 'Second Grade Math', 'Third Grade Math', 'Fourth Grade Math', 
        'Fifth Grade Math', 'Sixth Grade Math', 'Seventh Grade Math', 'Eighth Grade Math', 
        'Introduction to Algebra', 'Intermediate Algebra', 'Advanced Algebra', 
        'Geometry', 'Trigonometry', 'Introduction to Calculus', 'Intermediate Calculus', 
        'Advanced Calculus', 'Probability and Statistics', 'Linear Algebra'
    ]
    for module_name in modules_math:
        module = Module(name=module_name, discipline=discipline_math)
        session.add(module)

    discipline_ml = Discipline(name='Machine Learning')
    session.add(discipline_ml)
    modules_ml = [
        'Introduction to Machine Learning', 'Classical Machine Learning', 
        'Deep Learning', 'Reinforcement Learning', 'Bayesian Machine Learning', 
        'Natural Language Processing', 'Computer Vision', 'Generative AI and Synthesis'
    ]
    for module_name in modules_ml:
        module = Module(name=module_name, discipline=discipline_ml)
        session.add(module)

    discipline_cogsci = Discipline(name='Cognitive Science')
    session.add(discipline_cogsci)
    modules_cogsci = [
        'Introduction to Cognitive Science', 'Cognitive Science Research Methods', 
        'Cognitive Neuroscience'
    ]
    for module_name in modules_cogsci:
        module = Module(name=module_name, discipline=discipline_cogsci)
        session.add(module)

    session.commit()

except SQLAlchemyError as e:
    print("Error occurred:", e)
    session.rollback()
finally:
    session.close()
    engine.dispose()
    print("Session closed and engine disposed")
