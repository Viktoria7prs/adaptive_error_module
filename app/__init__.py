from flask import Flask
from app.config import Config
from app.routes import error_bp
from app.views import main_bp
from app.services.db_utils import init_database   

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    init_database()
    
    app.register_blueprint(error_bp)
    app.register_blueprint(main_bp)
    
    return app