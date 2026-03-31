from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models.dm import DirectMessage
from models.friendship import Friendship
from models.user import User
from sqlalchemy import or_, and_

dms_bp = Blueprint("dms", __name__)


def are_friends(a, b):
    f = Friendship.query.filter(
        or_(
            and_(Friendship.requester_id == a, Friendship.receiver_id == b),
            and_(Friendship.requester_id == b, Friendship.receiver_id == a),
        ),
        Friendship.status == "accepted",
    ).first()
    return f is not None


@dms_bp.route("/conversations", methods=["GET"])
@jwt_required()
def conversations():
    user_id = get_jwt_identity()
    msgs = DirectMessage.query.filter(
        or_(DirectMessage.sender_id == user_id, DirectMessage.receiver_id == user_id)
    ).order_by(DirectMessage.created_at.desc()).all()

    seen = set()
    convos = []
    for m in msgs:
        other_id = m.receiver_id if m.sender_id == user_id else m.sender_id
        if other_id not in seen:
            seen.add(other_id)
            other = User.query.get(other_id)
            unread = DirectMessage.query.filter_by(
                sender_id=other_id, receiver_id=user_id, is_read=False
            ).count()
            convos.append({
                "user": other.to_dict(),
                "last_message": m.to_dict(),
                "unread": unread,
            })
    return jsonify(convos), 200


@dms_bp.route("/<int:other_id>", methods=["GET"])
@jwt_required()
def get_dm_history(other_id):
    user_id = get_jwt_identity()
    if not are_friends(user_id, other_id):
        return jsonify({"error": "You can only DM friends"}), 403

    # mark as read
    DirectMessage.query.filter_by(sender_id=other_id, receiver_id=user_id, is_read=False).update({"is_read": True})
    db.session.commit()

    msgs = DirectMessage.query.filter(
        or_(
            and_(DirectMessage.sender_id == user_id, DirectMessage.receiver_id == other_id),
            and_(DirectMessage.sender_id == other_id, DirectMessage.receiver_id == user_id),
        )
    ).order_by(DirectMessage.created_at.asc()).limit(100).all()

    return jsonify([m.to_dict() for m in msgs]), 200
