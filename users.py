from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.user import User

users_bp = Blueprint("users", __name__)


@users_bp.route("/search", methods=["GET"])
@jwt_required()
def search():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify([]), 200

    results = User.query.filter(
        (User.username.ilike(f"%{q}%")) | (User.display_name.ilike(f"%{q}%"))
    ).limit(20).all()

    return jsonify([u.to_dict() for u in results]), 200


@users_bp.route("/<int:user_id>", methods=["GET"])
@jwt_required()
def get_user(user_id):
    user = User.query.get_or_404(user_id)
    return jsonify(user.to_dict()), 200


@users_bp.route("/by-username/<string:username>", methods=["GET"])
@jwt_required()
def get_by_username(username):
    user = User.query.filter_by(username=username.lower()).first_or_404()
    return jsonify(user.to_dict()), 200
