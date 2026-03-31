from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app import db
from models.channel import Channel, ChannelMessage

channels_bp = Blueprint("channels", __name__)


@channels_bp.route("/", methods=["GET"])
@jwt_required()
def list_channels():
    channels = Channel.query.filter_by(is_public=True).order_by(Channel.created_at.desc()).all()
    return jsonify([c.to_dict() for c in channels]), 200


@channels_bp.route("/", methods=["POST"])
@jwt_required()
def create_channel():
    user_id = get_jwt_identity()
    data = request.get_json()

    if not data.get("name"):
        return jsonify({"error": "Channel name required"}), 400

    channel = Channel(
        name=data["name"].strip(),
        description=data.get("description", ""),
        owner_id=user_id,
        channel_type=data.get("channel_type", "text"),
        is_public=data.get("is_public", True),
    )
    db.session.add(channel)
    db.session.commit()
    return jsonify(channel.to_dict()), 201


@channels_bp.route("/<int:channel_id>", methods=["GET"])
@jwt_required()
def get_channel(channel_id):
    channel = Channel.query.get_or_404(channel_id)
    return jsonify(channel.to_dict()), 200


@channels_bp.route("/<int:channel_id>", methods=["DELETE"])
@jwt_required()
def delete_channel(channel_id):
    user_id = get_jwt_identity()
    channel = Channel.query.get_or_404(channel_id)
    if channel.owner_id != user_id:
        return jsonify({"error": "Not authorized"}), 403
    db.session.delete(channel)
    db.session.commit()
    return jsonify({"message": "Deleted"}), 200


@channels_bp.route("/<int:channel_id>/messages", methods=["GET"])
@jwt_required()
def get_messages(channel_id):
    Channel.query.get_or_404(channel_id)
    page = request.args.get("page", 1, type=int)
    msgs = (
        ChannelMessage.query.filter_by(channel_id=channel_id)
        .order_by(ChannelMessage.created_at.asc())
        .paginate(page=page, per_page=50, error_out=False)
    )
    return jsonify({
        "messages": [m.to_dict() for m in msgs.items],
        "has_next": msgs.has_next,
        "page": page,
    }), 200
