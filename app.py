from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_jwt_extended import JWTManager
from flask_socketio import SocketIO
from flask_cors import CORS
import os

db = SQLAlchemy()
bcrypt = Bcrypt()
jwt = JWTManager()
socketio = SocketIO(cors_allowed_origins="*", async_mode="gevent")


def create_app():
    app = Flask(__name__)

    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-me-in-prod")
    app.config["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET_KEY", "jwt-change-me")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "sqlite:///phorvex.db"
    ).replace("postgres://", "postgresql://")  # fix Fly.io postgres URL prefix
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8MB upload limit

    CORS(app, resources={r"/api/*": {"origins": "*"}})

    db.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)
    socketio.init_app(app)

    from models.user import User
    from models.friendship import Friendship
    from models.channel import Channel, ChannelMessage
    from models.dm import DirectMessage

    with app.app_context():
        db.create_all()

    from routes.auth import auth_bp
    from routes.users import users_bp
    from routes.friends import friends_bp
    from routes.channels import channels_bp
    from routes.dms import dms_bp
    from routes.calls import calls_bp

    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(friends_bp, url_prefix="/api/friends")
    app.register_blueprint(channels_bp, url_prefix="/api/channels")
    app.register_blueprint(dms_bp, url_prefix="/api/dms")
    app.register_blueprint(calls_bp, url_prefix="/api/calls")

    import events  # register socket.io events

    return app


if __name__ == "__main__":
    app = create_app()
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
