from app import db
from datetime import datetime


class Channel(db.Model):
    __tablename__ = "channels"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    description = db.Column(db.String(280), default="")
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    channel_type = db.Column(db.String(16), default="text")  # text | voice | video
    is_public = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    owner = db.relationship("User", backref="owned_channels")
    messages = db.relationship("ChannelMessage", backref="channel", lazy="dynamic", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "owner_id": self.owner_id,
            "owner": self.owner.to_dict() if self.owner else None,
            "channel_type": self.channel_type,
            "is_public": self.is_public,
            "created_at": self.created_at.isoformat(),
            "message_count": self.messages.count(),
        }


class ChannelMessage(db.Model):
    __tablename__ = "channel_messages"

    id = db.Column(db.Integer, primary_key=True)
    channel_id = db.Column(db.Integer, db.ForeignKey("channels.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "channel_id": self.channel_id,
            "user_id": self.user_id,
            "author": self.author.to_dict(),
            "content": self.content,
            "created_at": self.created_at.isoformat(),
        }
