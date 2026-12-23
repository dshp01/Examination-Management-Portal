import os
from flask import Flask, render_template
from flask_login import LoginManager
from config import Config
from models import db, User
from seed_data import seed_database
from routes import register_blueprints

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'warning'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    register_blueprints(app)

    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('base.html', error_code=404, error_message='The requested page was not found.'), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('base.html', error_code=500, error_message='An internal application error occurred.'), 500

    with app.app_context():
        db.create_all()
        seed_database()

    return app

app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    print(f"Portal running at http://127.0.0.1:{port}")
    app.run(host='127.0.0.1', port=port, debug=True)
