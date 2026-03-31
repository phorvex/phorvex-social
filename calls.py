from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models.friendship import Friendship
from models.user import User
from sqlalchemy import or_, and_

calls_bp = Blueprint("calls", __name__)


@calls_bp.route("/token/<int:target_id>", methods=["GET"])
@jwt_required()
def get_call_token(target_id):
    """
    Returns metadata needed for the frontend to initiate a WebRTC call.
    Actual signaling happens over Socket.IO (see events.py).
    Only friends can call each other.
    """
    user_id = get_jwt_identity()

    f = Friendship.query.filter(
        or_(
            and_(Friendship.requester_id == user_id, Friendship.receiver_id == target_id),
            and_(Friendship.requester_id == target_id, Friendship.receiver_id == user_id),
        ),
        Friendship.status == "accepted",
    ).first()

    if not f:
        return jsonify({"error": "You can only call friends"}), 403

    target = User.query.get_or_404(target_id)
    caller = User.query.get(user_id)

    return jsonify({
        "caller": caller.to_dict(),
        "target": target.to_dict(),
        "room_id": f"call_{min(user_id, target_id)}_{max(user_id, target_id)}",
    }), 200
