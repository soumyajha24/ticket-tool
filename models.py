from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    role = db.Column(db.String(20), nullable=False, default="employee")  # employee / agent / admin
    department = db.Column(db.String(50), nullable=True)  # for agents: IT, HR, Finance, Admin
    avatar_initials = db.Column(db.String(4), nullable=True)

    tickets_raised = db.relationship("Ticket", foreign_keys="Ticket.employee_id", backref="employee", lazy=True)
    tickets_assigned = db.relationship("Ticket", foreign_keys="Ticket.agent_id", backref="agent", lazy=True)
    comments = db.relationship("Comment", backref="author", lazy=True)
    notifications = db.relationship("Notification", backref="user", lazy=True)

    def __repr__(self):
        return f"<User {self.name} ({self.role})>"


class Ticket(db.Model):
    __tablename__ = "tickets"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    department = db.Column(db.String(50), nullable=False)  # IT, HR, Finance, Admin
    urgency = db.Column(db.String(20), nullable=False, default="medium")  # low / medium / high / critical
    status = db.Column(db.String(20), nullable=False, default="open")  # open / in_progress / resolved / closed
    ai_category_suggestion = db.Column(db.String(50), nullable=True)
    ai_urgency_suggestion = db.Column(db.String(20), nullable=True)
    ai_draft_reply = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = db.Column(db.DateTime, nullable=True)

    employee_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    agent_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    comments = db.relationship("Comment", backref="ticket", lazy=True, cascade="all, delete-orphan")
    notifications = db.relationship("Notification", backref="ticket", lazy=True, cascade="all, delete-orphan")

    @property
    def status_badge_class(self):
        return {
            "open": "badge-open",
            "in_progress": "badge-progress",
            "resolved": "badge-resolved",
            "closed": "badge-closed",
        }.get(self.status, "badge-open")

    @property
    def urgency_badge_class(self):
        return {
            "low": "urgency-low",
            "medium": "urgency-medium",
            "high": "urgency-high",
            "critical": "urgency-critical",
        }.get(self.urgency, "urgency-medium")

    @property
    def status_label(self):
        return self.status.replace("_", " ").title()

    def __repr__(self):
        return f"<Ticket #{self.id} {self.title[:30]}>"


class Comment(db.Model):
    __tablename__ = "comments"
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    is_internal = db.Column(db.Boolean, default=False)  # internal agent note vs public reply
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    def __repr__(self):
        return f"<Comment by {self.author_id} on Ticket {self.ticket_id}>"


class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    message = db.Column(db.String(300), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    link = db.Column(db.String(200), nullable=True)

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    ticket_id = db.Column(db.Integer, db.ForeignKey("tickets.id"), nullable=True)

    def __repr__(self):
        return f"<Notification for User {self.user_id}>"
