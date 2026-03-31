from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models.user import User
from models.friendship import Friendship
from sqlalchemy import or_, and_

friends_bp = Blueprint("friends", __name__)


def get_friendship(user_a, user_b):
    return Friendship.query.filter(
        or_(
            and_(Friendship.requester_id == user_a, Friendship.receiver_id == user_b),
            and_(Friendship.requester_id == user_b, Friendship.receiver_id == user_a),
        )
    ).first()


@friends_bp.route("/", methods=["GET"])
@jwt_required()
def list_friends():
    user_id = get_jwt_identity()
    friendships = Friendship.query.filter(
        or_(Friendship.requester_id == user_id, Friendship.receiver_id == user_id),
        Friendship.status == "accepted",
    ).all()

    friends = []
    for f in friendships:
        friend_id = f.receiver_id if f.requester_id == user_id else f.requester_id
        friend = User.query.get(friend_id)
        if friend:
            friends.append(friend.to_dict())

    return jsonify(friends), 200


@friends_bp.route("/requests", methods=["GET"])
@jwt_required()
def pending_requests():
    user_id = get_jwt_identity()
    incoming = Friendship.query.filter_by(receiver_id=user_id, status="pending").all()
    outgoing = Friendship.query.filter_by(requester_id=user_id, status="pending").all()

    return jsonify({
        "incoming": [
            {**f.to_dict(), "user": User.query.get(f.requester_id).to_dict()}
            for f in incoming
        ],
        "outgoing": [
            {**f.to_dict(), "user": User.query.get(f.receiver_id).to_dict()}
            for f in outgoing
        ],
    }), 200


@friends_bp.route("/request/<int:target_id>", methods=["POST"])
@jwt_required()
def send_request(target_id):
    user_id = get_jwt_identity()
    if user_id == target_id:
        return jsonify({"error": "Cannot friend yourself"}), 400

    if not User.query.get(target_id):
        return jsonify({"error": "User not found"}), 404

    existing = get_friendship(user_id, target_id)
    if existing:
        return jsonify({"error": "Friendship already exists", "status": existing.status}), 409

    f = Friendship(requester_id=user_id, receiver_id=target_id, status="pending")
    db.session.add(f)
    db.session.commit()
    return jsonify(f.to_dict()), 201


@friends_bp.route("/respond/<int:friendship_id>", methods=["PUT"])
@jwt_required()
def respond(friendship_id):
    user_id = get_jwt_identity()
    f = Friendship.query.get_or_404(friendship_id)

    if f.receiver_id != user_id:
        return jsonify({"error": "Not authorized"}), 403

    action = request.get_json().get("action")
    if action == "accept":
        f.status = "accepted"
    elif action == "decline":
        db.session.delete(f)
        db.session.commit()
        return jsonify({"message": "Request declined"}), 200
    else:
        return jsonify({"error": "Invalid action"}), 400

    db.session.commit()
    return jsonify(f.to_dict()), 200


@friends_bp.route("/remove/<int:target_id>", methods=["DELETE"])
@jwt_required()
def remove_friend(target_id):
    user_id = get_jwt_identity()
    f = get_friendship(user_id, target_id)
    if not f:
        return jsonify({"error": "Not friends"}), 404

    db.session.delete(f)
    db.session.commit()
    return jsonify({"message": "Friend removed"}), 200


@friends_bp.route("/status/<int:target_id>", methods=["GET"])
@jwt_required()
def friendship_status(target_id):
    user_id = get_jwt_identity()
    f = get_friendship(user_id, target_id)
    if not f:
        return jsonify({"status": "none"}), 200
    return jsonify({"status": f.status, "friendship_id": f.id, "requester_id": f.requester_id}), 200
