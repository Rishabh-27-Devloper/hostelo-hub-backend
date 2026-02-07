from flask import Flask, jsonify, request, render_template,send_from_directory
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from datetime import timedelta
from datetime import datetime, timedelta
from dotenv import load_dotenv
import configparser
from routes.admin import admin_bp
from routes.user import user_bp

import os
from extentions import db
load_dotenv()
import logging

logging.basicConfig(
    filename="flask.log",
    level=logging.ERROR,
    format="%(asctime)s %(levelname)s %(message)s",
)

app = Flask(__name__)

app.register_blueprint(admin_bp)
app.register_blueprint(user_bp)

CORS(app, resources={
        r"/*/*": {
            "origins": ["http://localhost:3000","https://40f55c8e00ac.ngrok-free.app"],  # React dev server
            "methods": ["GET", "POST", "PUT", "DELETE"],
            "allow_headers": ["Content-Type", "Authorization"]
        }
    })
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=1)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///main_base.db'
app.config['JWT_SECRET_KEY'] = "d9e8255bd19d9aeb7f94f7c9950072d32ce8180c3dbf78af0176de8270644a7f"
app.config['SECRET_KEY'] = "d9e8255bd19d9aeb7f94f7c9950072d32ce8180c3dbf78af0176de8270644a7f"
app.config['SESSION_TYPE'] = 'filesystem'
app.config['PERMANENT_SESSION_LIFETIME'] = 86400  # 1 day in seconds
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'hostels')

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

jwt = JWTManager(app)
db.init_app(app)

@app.errorhandler(404)
def not_found(error):
    """404 error handler"""
    if request.path.startswith('/api/'):
        return jsonify({'success': False, 'error': 'Not found'}), 404
    return render_template('user/404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """500 error handler"""
    if request.path.startswith('/api/'):
        return jsonify({'success': False, 'error': 'Internal server error'}), 500
    return render_template('user/500.html'), 500

@app.route('/service-worker.js')
def service_worker():
    return send_from_directory('.', 'service-worker.js', mimetype='application/javascript')

# Manifest route
@app.route('/manifest.json')
def manifest():
    return send_from_directory('.', 'manifest.json', mimetype='application/json')

# Offline page route
@app.route('/offline')
def offline():
    return render_template('offline.html')

@app.route("/log")
def logg():
    txt = ""
    with open("flask.log", 'r') as file:
        txt = file.read()
    return "<br>".join(txt.split("\n"))


if __name__ == '__main__':
    # with app.app_context():
    #     db.create_all()
    app.run(host="0.0.0.0",debug=True)