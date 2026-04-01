import os
from dotenv import load_dotenv
load_dotenv('apis.env')
from flask import Flask
from config import Config
from models import db

import logging

class NoHeartbeatLogFilter(logging.Filter):
    def filter(self, record):
        return '/api/heartbeat' not in record.getMessage()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Silence werkzeug logs for heartbeats to avoid console spam
    logging.getLogger('werkzeug').addFilter(NoHeartbeatLogFilter())

    # Initialize extensions
    db.init_app(app)

    # Ensure reports dir exists
    if app.config.get('REPORTS_DIR'):
        os.makedirs(app.config['REPORTS_DIR'], exist_ok=True)

    # Register blueprints
    from routes.api_routes import api_bp
    from routes.web_routes import web_bp
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(web_bp)
    
    # Start background tasks
    from core.heartbeat_engine import start_heartbeat_engine
    start_heartbeat_engine(app)

    return app

if __name__ == '__main__':
    app = create_app()
    with app.app_context():
        # Create tables based on models.py (Requires smartg_db to exist)
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
