""""
Persona Table:

id (primary key)
name (string)
img_url (string)
headline (string)
description (text)
configuration_prompt # JSON to track metadata. One to many for the sake of versioning
created_at (timestamp)
updated_at (timestamp)

"""




import os
import sys
import frontmatter
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
from dotenv import load_dotenv

# Add the project root directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gallery.models import Base, Persona
from gallery import db

# Load environment variables
load_dotenv()

# Set the DB_CONNECTION_STRING
connection_string = os.getenv('APPSETTING_DB_CONNECTION_STRING')

# Create an engine, drop everything, and create the tables anew
engine = create_engine(connection_string, echo=True)
Base.metadata.drop_all(engine, tables=[Persona.__table__])
Base.metadata.create_all(engine)

# Create initial data
Session = sessionmaker(bind=engine)
session = Session()

def parse_markdown_file(file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        content = file.read()
        metadata = frontmatter.loads(content)
        return metadata

try:
    connection = engine.connect()
    print("Successfully connected!")

    # Path to Obsidian vault
    obsidian_vault_path = '/local/obsidian-vault'
    for filename in os.listdir(obsidian_vault_path):
        if filename.endswith('.md'):
            file_path = os.path.join(obsidian_vault_path, filename)
            metadata = parse_markdown_file(file_path)
            
            persona = Persona(
                name=metadata.get('name'),
                description=metadata.get('description'),
                configuration_prompt=metadata.get('configuration_prompt'),
                chat_link=metadata.get('chat_link'),
                img_link=metadata.get('img_link')
            )
            session.add(persona)
    
    session.commit()

    # Query the database for confirmation
    personas = session.query(Persona).all()
    print("Personas:")
    for persona in personas:
        print(f"ID: {persona.id}, Name: {persona.name}, Description: {persona.description}")

    connection.close()
except SQLAlchemyError as e:
    print("Error occurred:", e)
    connection.close()
finally:
    session.close()
    engine.dispose()
    print("Session closed and engine disposed")
