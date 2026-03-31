from flask_socketio import emit, join_room, leave_room
from flask_jwt_extended import decode_token
from app import socketio, db
from models.user import User
from models.channel import ChannelMessage
from models.dm import DirectMessage
from models.friendship import Friendship
from sqlalchemy import or_, and_

# map socket sid -> user_id
connected_users = {}


def get_user_from_token(token):
    try:
        data = decode_token(token)
        return data["sub"]
    except Exception:
        return None


# ── Connection ────────────────────────────────────────────────────────────────

@socketio.on("connect")
def on_connect(auth):
    token = (auth or {}).get("token")
    user_id = get_user_from_token(token) if token else None
    if not user_id:
        return False  # reject

    from flask_socketio import request as sock_req
    connected_users[sock_req.sid] = user_id
    user = User.query.get(user_id)
    if user:
        user.is_online = True
        db.session.commit()
        emit("user_online", {"user_id": user_id}, broadcast=True)


@socketio.on("disconnect")
def on_disconnect():
    from flask_socketio import request as sock_req
    user_id = connected_users.pop(sock_req.sid, None)
    if user_id:
        # mark offline only if no other sessions
        if user_id not in connected_users.values():
            user = User.query.get(user_id)
            if user:
                user.is_online = False
                db.session.commit()
                emit("user_offline", {"user_id": user_id}, broadcast=True)


# ── Channel Chat ──────────────────────────────────────────────────────────────

@socketio.on("join_channel")
def on_join_channel(data):
    from flask_socketio import request as sock_req
    user_id = connected_users.get(sock_req.sid)
    if not user_id:
        return
    channel_id = data.get("channel_id")
    join_room(f"channel_{channel_id}")
    emit("joined_channel", {"channel_id": channel_id}, room=sock_req.sid)


@socketio.on("leave_channel")
def on_leave_channel(data):
    channel_id = data.get("channel_id")
    leave_room(f"channel_{channel_id}")


@socketio.on("channel_message")
def on_channel_message(data):
    from flask_socketio import request as sock_req
    user_id = connected_users.get(sock_req.sid)
    if not user_id:
        return

    channel_id = data.get("channel_id")
    content = (data.get("content") or "").strip()
    if not content or not channel_id:
        return

    msg = ChannelMessage(channel_id=channel_id, user_id=user_id, content=content)
    db.session.add(msg)
    db.session.commit()

    emit("new_channel_message", msg.to_dict(), room=f"channel_{channel_id}")


# ── Direct Messages ───────────────────────────────────────────────────────────

@socketio.on("join_dm")
def on_join_dm(data):
    from flask_socketio import request as sock_req
    user_id = connected_users.get(sock_req.sid)
    other_id = data.get("other_id")
    room = f"dm_{min(user_id, other_id)}_{max(user_id, other_id)}"
    join_room(room)


@socketio.on("dm_message")
def on_dm_message(data):
    from flask_socketio import request as sock_req
    user_id = connected_users.get(sock_req.sid)
    if not user_id:
        return

    receiver_id = data.get("receiver_id")
    content = (data.get("content") or "").strip()
    if not content or not receiver_id:
        return

    # friends-only enforcement
    f = Friendship.query.filter(
        or_(
            and_(Friendship.requester_id == user_id, Friendship.receiver_id == receiver_id),
            and_(Friendship.requester_id == receiver_id, Friendship.receiver_id == user_id),
        ),
        Friendship.status == "accepted",
    ).first()

    if not f:
        return

    msg = DirectMessage(sender_id=user_id, receiver_id=receiver_id, content=content)
    db.session.add(msg)
    db.session.commit()

    room = f"dm_{min(user_id, receiver_id)}_{max(user_id, receiver_id)}"
    emit("new_dm_message", msg.to_dict(), room=room)


# ── WebRTC Signaling ──────────────────────────────────────────────────────────

@socketio.on("call_offer")
def on_call_offer(data):
    from flask_socketio import request as sock_req
    caller_id = connected_users.get(sock_req.sid)
    target_id = data.get("target_id")
    # find target socket
    target_sids = [sid for sid, uid in connected_users.items() if uid == target_id]
    for sid in target_sids:
        emit("incoming_call", {
            "caller_id": caller_id,
            "offer": data.get("offer"),
            "call_type": data.get("call_type", "video"),
        }, room=sid)


@socketio.on("call_answer")
def on_call_answer(data):
    from flask_socketio import request as sock_req
    answerer_id = connected_users.get(sock_req.sid)
    caller_id = data.get("caller_id")
    caller_sids = [sid for sid, uid in connected_users.items() if uid == caller_id]
    for sid in caller_sids:
        emit("call_answered", {"answer": data.get("answer"), "answerer_id": answerer_id}, room=sid)


@socketio.on("ice_candidate")
def on_ice_candidate(data):
    from flask_socketio import request as sock_req
    target_id = data.get("target_id")
    target_sids = [sid for sid, uid in connected_users.items() if uid == target_id]
    for sid in target_sids:
        emit("ice_candidate", {"candidate": data.get("candidate")}, room=sid)


@socketio.on("call_end")
def on_call_end(data):
    from flask_socketio import request as sock_req
    target_id = data.get("target_id")
    target_sids = [sid for sid, uid in connected_users.items() if uid == target_id]
    for sid in target_sids:
        emit("call_ended", {}, room=sid)


# ── Channel Voice/Video room join ─────────────────────────────────────────────

@socketio.on("join_channel_call")
def on_join_channel_call(data):
    from flask_socketio import request as sock_req
    user_id = connected_users.get(sock_req.sid)
    channel_id = data.get("channel_id")
    room = f"channelcall_{channel_id}"
    join_room(room)
    emit("peer_joined_channel_call", {"user_id": user_id, "channel_id": channel_id}, room=room, include_self=False)


@socketio.on("leave_channel_call")
def on_leave_channel_call(data):
    from flask_socketio import request as sock_req
    user_id = connected_users.get(sock_req.sid)
    channel_id = data.get("channel_id")
    room = f"channelcall_{channel_id}"
    leave_room(room)
    emit("peer_left_channel_call", {"user_id": user_id, "channel_id": channel_id}, room=room)


@socketio.on("channel_call_signal")
def on_channel_call_signal(data):
    target_id = data.get("target_id")
    target_sids = [sid for sid, uid in connected_users.items() if uid == target_id]
    from flask_socketio import request as sock_req
    sender_id = connected_users.get(sock_req.sid)
    for sid in target_sids:
        emit("channel_call_signal", {"signal": data.get("signal"), "sender_id": sender_id}, room=sid)
