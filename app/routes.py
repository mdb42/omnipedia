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

