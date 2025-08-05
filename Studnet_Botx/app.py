import logging
from logging.handlers import RotatingFileHandler
from flask import Flask, jsonify, render_template, request, redirect, url_for
from flask_migrate import Migrate
from config import Config
from db import db
from models import CGPA, Parent, Student, Attendance,ExtracurricularActivity  # Ensure these models are defined to interact with the respective tables
import os

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate = Migrate(app, db)
    # Register Blueprints
    from routes import routes_bp, admin_bp
    from my_dashboard import my_dashboard_bp  # Ensure this is imported as a Blueprint
    app.register_blueprint(routes_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(my_dashboard_bp, url_prefix='/dashboard')

    @app.route('/parentlogin')
    def parent_login():
        return render_template('ParentLogin.html')
    @app.route('/parentsignup')
    def parent_sigup():
        return render_template('Parentsignup.html')

    # Configure logging
    handler = RotatingFileHandler('app.log', maxBytes=10000, backupCount=1)
    handler.setLevel(logging.DEBUG)
    formatter = logging.Formatter('%(asctime)s %(levelname)s %(message)s')
    handler.setFormatter(formatter)
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.DEBUG)

    # Set the environment variable for Google Dialogflow credentials
    os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = 'c:/Users/ADMIN/Git_Shell/Studnet_Botx/Google-DialogflowKey.json'

    return app  # Ensure the app instance is returned

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
