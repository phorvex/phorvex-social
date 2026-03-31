from app import db
from datetime import datetime


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(64), nullable=False)
    bio = db.Column(db.String(280), default="")
    avatar_url = db.Column(db.String(256), default="")
    is_online = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # relationships
    sent_friend_requests = db.relationship(
        "Friendship", foreign_keys="Friendship.requester_id", backref="requester", lazy="dynamic"
    )
    received_friend_requests = db.relationship(
        "Friendship", foreign_keys="Friendship.receiver_id", backref="receiver", lazy="dynamic"
    )
    messages_sent = db.relationship("DirectMessage", foreign_keys="DirectMessage.sender_id", backref="sender", lazy="dynamic")
    channel_messages = db.relationship("ChannelMessage", backref="author", lazy="dynamic")

    def to_dict(self, include_email=False):
        d = {
            "id": self.id,
            "username": self.username,
            "display_name": self.display_name,
            "bio": self.bio,
            "avatar_url": self.avatar_url or f"https://api.dicebear.com/8.x/shapes/svg?seed={self.username}",
            "is_online": self.is_online,
            "created_at": self.created_at.isoformat(),
        }
        if include_email:
            d["email"] = self.email
        return d
