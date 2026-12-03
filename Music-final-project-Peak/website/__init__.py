import os
from flask import Flask
from flask_login import LoginManager
from sqlalchemy.exc import ArgumentError
from sqlalchemy.engine import make_url
from .db import db, seed_if_empty


BASE_DIR = os.path.abspath(os.path.dirname(__file__))


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret')

    database_url = os.environ.get('DATABASE_URL')
    if not database_url:
        raise RuntimeError(
            'DATABASE_URL is required. Configure it with a MySQL URL using mysql+pymysql://.'
        )
    try:
        database_url = make_url(database_url)
    except ArgumentError:
        raise RuntimeError('DATABASE_URL is not a valid SQLAlchemy URL.') from None
    if database_url.drivername != 'mysql+pymysql' or not database_url.database:
        raise RuntimeError(
            'DATABASE_URL must use mysql+pymysql and specify a MySQL database name.'
        )
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_pre_ping': True}

    # Uploads
    app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'songs')
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    app.config['ALLOWED_EXTENSIONS'] = {'mp3', 'wav', 'ogg'}

    # Initialize extensions
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    # user loader is defined in db.User class via query
    from .db import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Blueprints
    from .views import views
    from .auth_routes import auth as auth_bp

    app.register_blueprint(views, url_prefix='/')
    app.register_blueprint(auth_bp, url_prefix='/')

    # Create DB and seed sample songs
    with app.app_context():
        seed_if_empty(app)

    return app
