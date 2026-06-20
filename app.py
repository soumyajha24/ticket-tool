"""
Internal Ticketing Tool — Flask Application
"""
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from datetime import datetime, timedelta
from sqlalchemy import func
from config import Config
from models import db, User, Ticket, Comment, Notification
import ai

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)


# ── Context Processors ─────────────────────────────────────────────────────────
@app.context_processor
def inject_globals():
    current_user = None
    unread_count = 0
    if "user_id" in session:
        current_user = User.query.get(session["user_id"])
        if current_user:
            unread_count = Notification.query.filter_by(
                user_id=current_user.id, is_read=False
            ).count()
    return dict(current_user=current_user, unread_count=unread_count, now=datetime.utcnow())


# ── Auth / Role Switcher ───────────────────────────────────────────────────────
@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))
    user = User.query.get(session["user_id"])
    if not user:
        session.clear()
        return redirect(url_for("login"))
    if user.role == "admin":
        return redirect(url_for("analytics"))
    if user.role == "agent":
        return redirect(url_for("agent_dashboard"))
    return redirect(url_for("employee_dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            session["user_id"] = user.id
            flash(f"Welcome back, {user.name.split()[0]}! 👋", "success")
            return redirect(url_for("index"))
        flash("User not found. Please try one of the demo accounts.", "error")
    users = User.query.all()
    return render_template("login.html", users=users)


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))


@app.route("/switch-user/<int:user_id>")
def switch_user(user_id):
    user = User.query.get_or_404(user_id)
    session["user_id"] = user.id
    flash(f"Switched to {user.name} ({user.role})", "info")
    return redirect(url_for("index"))


def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    from functools import wraps
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if "user_id" not in session:
                return redirect(url_for("login"))
            user = User.query.get(session["user_id"])
            if not user or user.role not in roles:
                flash("Access denied.", "error")
                return redirect(url_for("index"))
            return f(*args, **kwargs)
        return decorated
    return decorator


# ── Employee Dashboard ─────────────────────────────────────────────────────────
@app.route("/employee")
@login_required
def employee_dashboard():
    user = User.query.get(session["user_id"])
    status_filter = request.args.get("status", "all")
    dept_filter = request.args.get("dept", "all")

    query = Ticket.query.filter_by(employee_id=user.id)
    if status_filter != "all":
        query = query.filter_by(status=status_filter)
    if dept_filter != "all":
        query = query.filter_by(department=dept_filter)

    tickets = query.order_by(Ticket.created_at.desc()).all()
    stats = {
        "open": Ticket.query.filter_by(employee_id=user.id, status="open").count(),
        "in_progress": Ticket.query.filter_by(employee_id=user.id, status="in_progress").count(),
        "resolved": Ticket.query.filter_by(employee_id=user.id, status="resolved").count(),
        "closed": Ticket.query.filter_by(employee_id=user.id, status="closed").count(),
    }
    return render_template(
        "employee/dashboard.html",
        tickets=tickets,
        stats=stats,
        status_filter=status_filter,
        dept_filter=dept_filter,
    )


@app.route("/tickets/new", methods=["GET", "POST"])
@login_required
def new_ticket():
    user = User.query.get(session["user_id"])
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        department = request.form.get("department", "IT")
        urgency = request.form.get("urgency", "medium")

        if not title or not description:
            flash("Title and description are required.", "error")
            return render_template("employee/new_ticket.html")

        ticket = Ticket(
            title=title,
            description=description,
            department=department,
            urgency=urgency,
            employee_id=user.id,
            status="open",
        )
        db.session.add(ticket)
        db.session.commit()

        # Notify all agents in that department
        agents = User.query.filter_by(role="agent", department=department).all()
        for agent in agents:
            notif = Notification(
                message=f"New {urgency} priority ticket: '{title[:50]}'",
                user_id=agent.id,
                ticket_id=ticket.id,
                link=f"/tickets/{ticket.id}",
            )
            db.session.add(notif)
        db.session.commit()

        flash("Ticket submitted successfully! 🎉", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket.id))

    return render_template("employee/new_ticket.html")


# ── Ticket Detail ──────────────────────────────────────────────────────────────
@app.route("/tickets/<int:ticket_id>")
@login_required
def ticket_detail(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    user = User.query.get(session["user_id"])
    comments = Comment.query.filter_by(ticket_id=ticket_id).order_by(Comment.created_at).all()

    # Filter internal notes for non-agents/admins
    if user.role == "employee":
        comments = [c for c in comments if not c.is_internal]

    # Fetch similar tickets (resolved only, shown on ticket page)
    resolved_tickets = Ticket.query.filter_by(
        department=ticket.department, status="resolved"
    ).filter(Ticket.id != ticket.id).order_by(Ticket.resolved_at.desc()).limit(10).all()

    similar_ids = []
    if resolved_tickets:
        rt_list = [{"id": t.id, "title": t.title, "description": t.description} for t in resolved_tickets]
        # Use keyword-based matching as fallback (faster, no AI call on page load)
        keywords = set(ticket.description.lower().split())
        for rt in rt_list:
            rt_keywords = set(rt["description"].lower().split())
            if len(keywords & rt_keywords) >= 3:
                similar_ids.append(rt["id"])
            if len(similar_ids) >= 3:
                break

    similar_tickets = Ticket.query.filter(Ticket.id.in_(similar_ids)).all() if similar_ids else []

    return render_template(
        "tickets/detail.html",
        ticket=ticket,
        comments=comments,
        similar_tickets=similar_tickets,
        current_user=user,
    )


@app.route("/tickets/<int:ticket_id>/comment", methods=["POST"])
@login_required
def add_comment(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    user = User.query.get(session["user_id"])
    content = request.form.get("content", "").strip()
    is_internal = request.form.get("is_internal") == "on"

    if not content:
        flash("Comment cannot be empty.", "error")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    comment = Comment(
        content=content,
        is_internal=is_internal and user.role in ["agent", "admin"],
        ticket_id=ticket_id,
        author_id=user.id,
    )
    db.session.add(comment)

    # Update ticket updated_at
    ticket.updated_at = datetime.utcnow()

    # Notify employee when agent replies
    if user.role in ["agent", "admin"] and not is_internal:
        notif = Notification(
            message=f"New reply on your ticket: '{ticket.title[:40]}'",
            user_id=ticket.employee_id,
            ticket_id=ticket_id,
            link=f"/tickets/{ticket_id}",
        )
        db.session.add(notif)

    db.session.commit()
    flash("Reply posted.", "success")
    return redirect(url_for("ticket_detail", ticket_id=ticket_id))


# ── Agent Dashboard ────────────────────────────────────────────────────────────
@app.route("/agent")
@role_required("agent", "admin")
def agent_dashboard():
    user = User.query.get(session["user_id"])
    status_filter = request.args.get("status", "all")
    urgency_filter = request.args.get("urgency", "all")

    query = Ticket.query
    if user.role == "agent":
        query = query.filter_by(department=user.department)
    if status_filter != "all":
        query = query.filter_by(status=status_filter)
    if urgency_filter != "all":
        query = query.filter_by(urgency=urgency_filter)

    tickets = query.order_by(
        Ticket.urgency.desc(),
        Ticket.created_at.asc()
    ).all()

    # Sort by urgency priority
    urgency_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    tickets.sort(key=lambda t: (urgency_order.get(t.urgency, 2), t.created_at))

    dept_stats = {}
    if user.role == "admin":
        for dept in ["IT", "HR", "Finance", "Admin"]:
            dept_stats[dept] = {
                "open": Ticket.query.filter_by(department=dept, status="open").count(),
                "in_progress": Ticket.query.filter_by(department=dept, status="in_progress").count(),
            }
    else:
        dept_stats[user.department] = {
            "open": Ticket.query.filter_by(department=user.department, status="open").count(),
            "in_progress": Ticket.query.filter_by(department=user.department, status="in_progress").count(),
        }

    return render_template(
        "agent/dashboard.html",
        tickets=tickets,
        dept_stats=dept_stats,
        status_filter=status_filter,
        urgency_filter=urgency_filter,
    )


@app.route("/tickets/<int:ticket_id>/update-status", methods=["POST"])
@role_required("agent", "admin")
def update_status(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    user = User.query.get(session["user_id"])
    new_status = request.form.get("status")

    valid_statuses = ["open", "in_progress", "resolved", "closed"]
    if new_status not in valid_statuses:
        flash("Invalid status.", "error")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    old_status = ticket.status
    ticket.status = new_status
    ticket.updated_at = datetime.utcnow()

    if new_status in ["resolved", "closed"] and not ticket.resolved_at:
        ticket.resolved_at = datetime.utcnow()

    if new_status == "in_progress" and not ticket.agent_id:
        ticket.agent_id = user.id

    # Notify employee of status change
    status_label = new_status.replace("_", " ").title()
    notif = Notification(
        message=f"Your ticket '{ticket.title[:40]}' status changed to {status_label}",
        user_id=ticket.employee_id,
        ticket_id=ticket_id,
        link=f"/tickets/{ticket_id}",
    )
    db.session.add(notif)
    db.session.commit()

    flash(f"Status updated to {status_label}.", "success")
    return redirect(url_for("ticket_detail", ticket_id=ticket_id))


@app.route("/tickets/<int:ticket_id>/assign", methods=["POST"])
@role_required("agent", "admin")
def assign_ticket(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)
    user = User.query.get(session["user_id"])
    ticket.agent_id = user.id
    if ticket.status == "open":
        ticket.status = "in_progress"
    ticket.updated_at = datetime.utcnow()

    notif = Notification(
        message=f"Your ticket '{ticket.title[:40]}' is now being handled",
        user_id=ticket.employee_id,
        ticket_id=ticket_id,
        link=f"/tickets/{ticket_id}",
    )
    db.session.add(notif)
    db.session.commit()
    flash("Ticket assigned to you.", "success")
    return redirect(url_for("ticket_detail", ticket_id=ticket_id))


# ── Analytics ──────────────────────────────────────────────────────────────────
@app.route("/analytics")
@role_required("admin", "agent")
def analytics():
    # Overall stats
    total_tickets = Ticket.query.count()
    open_tickets = Ticket.query.filter_by(status="open").count()
    in_progress_tickets = Ticket.query.filter_by(status="in_progress").count()
    resolved_tickets = Ticket.query.filter(Ticket.status.in_(["resolved", "closed"])).count()

    # By department
    dept_data = {}
    for dept in ["IT", "HR", "Finance", "Admin"]:
        dept_data[dept] = {
            "total": Ticket.query.filter_by(department=dept).count(),
            "open": Ticket.query.filter_by(department=dept, status="open").count(),
            "in_progress": Ticket.query.filter_by(department=dept, status="in_progress").count(),
            "resolved": Ticket.query.filter(
                Ticket.department == dept, Ticket.status.in_(["resolved", "closed"])
            ).count(),
        }

    # By urgency
    urgency_data = {}
    for urg in ["low", "medium", "high", "critical"]:
        urgency_data[urg] = Ticket.query.filter_by(urgency=urg).count()

    # Avg resolution time (for resolved tickets)
    resolved = Ticket.query.filter(
        Ticket.status.in_(["resolved", "closed"]),
        Ticket.resolved_at.isnot(None)
    ).all()
    avg_resolution_hours = 0
    if resolved:
        total_hours = sum(
            (t.resolved_at - t.created_at).total_seconds() / 3600
            for t in resolved
            if t.resolved_at and t.created_at
        )
        avg_resolution_hours = round(total_hours / len(resolved), 1)

    # Tickets per day (last 14 days)
    daily_data = []
    for i in range(13, -1, -1):
        day = datetime.utcnow().date() - timedelta(days=i)
        count = Ticket.query.filter(
            func.date(Ticket.created_at) == day
        ).count()
        daily_data.append({"date": day.strftime("%b %d"), "count": count})

    # Top performing agents
    agents = User.query.filter_by(role="agent").all()
    agent_stats = []
    for agent in agents:
        resolved_count = Ticket.query.filter(
            Ticket.agent_id == agent.id,
            Ticket.status.in_(["resolved", "closed"])
        ).count()
        total_assigned = Ticket.query.filter_by(agent_id=agent.id).count()
        agent_stats.append({
            "name": agent.name,
            "department": agent.department,
            "resolved": resolved_count,
            "total": total_assigned,
            "initials": agent.avatar_initials,
        })
    agent_stats.sort(key=lambda x: x["resolved"], reverse=True)

    return render_template(
        "analytics.html",
        total=total_tickets,
        open_count=open_tickets,
        in_progress=in_progress_tickets,
        resolved=resolved_tickets,
        dept_data=dept_data,
        urgency_data=urgency_data,
        avg_resolution_hours=avg_resolution_hours,
        daily_data=daily_data,
        agent_stats=agent_stats,
    )


# ── Notifications ──────────────────────────────────────────────────────────────
@app.route("/notifications")
@login_required
def notifications():
    user = User.query.get(session["user_id"])
    notifs = Notification.query.filter_by(user_id=user.id).order_by(
        Notification.created_at.desc()
    ).limit(50).all()
    # Mark all as read
    Notification.query.filter_by(user_id=user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return render_template("notifications.html", notifications=notifs)


@app.route("/notifications/read-all", methods=["POST"])
@login_required
def mark_all_read():
    user = User.query.get(session["user_id"])
    Notification.query.filter_by(user_id=user.id, is_read=False).update({"is_read": True})
    db.session.commit()
    return jsonify({"success": True})


# ── AI API Endpoints ───────────────────────────────────────────────────────────
@app.route("/api/ai/categorize", methods=["POST"])
@login_required
def api_categorize():
    data = request.get_json()
    title = data.get("title", "")
    description = data.get("description", "")
    if not title and not description:
        return jsonify({"error": "Title and description required"}), 400
    result = ai.categorize_ticket(title, description)
    return jsonify(result)


@app.route("/api/ai/similar", methods=["POST"])
@login_required
def api_similar():
    data = request.get_json()
    description = data.get("description", "")
    dept = data.get("department", "")
    if not description:
        return jsonify({"tickets": []}), 200

    resolved_tickets = Ticket.query.filter(
        Ticket.status.in_(["resolved", "closed"]),
        Ticket.department == dept if dept else True,
    ).order_by(Ticket.resolved_at.desc()).limit(20).all()

    rt_list = [{"id": t.id, "title": t.title, "description": t.description} for t in resolved_tickets]
    similar_ids = ai.find_similar_tickets(description, rt_list)

    tickets_data = []
    for tid in similar_ids:
        t = Ticket.query.get(tid)
        if t:
            # Get resolution comment
            res_comment = Comment.query.filter_by(
                ticket_id=t.id, is_internal=False
            ).order_by(Comment.created_at.desc()).first()
            tickets_data.append({
                "id": t.id,
                "title": t.title,
                "department": t.department,
                "urgency": t.urgency,
                "resolution": res_comment.content if res_comment else "No resolution comment.",
                "url": url_for("ticket_detail", ticket_id=t.id),
            })

    return jsonify({"tickets": tickets_data})


@app.route("/api/ai/draft/<int:ticket_id>", methods=["POST"])
@role_required("agent", "admin")
def api_draft_reply(ticket_id):
    ticket = Ticket.query.get_or_404(ticket_id)

    # Get similar resolved tickets
    resolved = Ticket.query.filter(
        Ticket.department == ticket.department,
        Ticket.status.in_(["resolved", "closed"]),
        Ticket.id != ticket.id,
    ).order_by(Ticket.resolved_at.desc()).limit(5).all()

    similar_data = []
    for rt in resolved:
        res_comment = Comment.query.filter_by(
            ticket_id=rt.id, is_internal=False
        ).order_by(Comment.created_at.desc()).first()
        similar_data.append({
            "title": rt.title,
            "description": rt.description,
            "resolution": res_comment.content if res_comment else "",
        })

    ticket_dict = {
        "title": ticket.title,
        "description": ticket.description,
        "department": ticket.department,
        "urgency": ticket.urgency,
        "status": ticket.status,
    }

    draft = ai.draft_reply(ticket_dict, similar_data)

    # Save draft to ticket
    ticket.ai_draft_reply = draft
    db.session.commit()

    return jsonify({"draft": draft})


# ── All Tickets (Admin/Agent view) ─────────────────────────────────────────────
@app.route("/tickets")
@role_required("agent", "admin")
def all_tickets():
    status_filter = request.args.get("status", "all")
    dept_filter = request.args.get("dept", "all")
    urgency_filter = request.args.get("urgency", "all")
    search = request.args.get("q", "").strip()

    user = User.query.get(session["user_id"])
    query = Ticket.query

    if user.role == "agent":
        query = query.filter_by(department=user.department)

    if status_filter != "all":
        query = query.filter_by(status=status_filter)
    if dept_filter != "all":
        query = query.filter_by(department=dept_filter)
    if urgency_filter != "all":
        query = query.filter_by(urgency=urgency_filter)
    if search:
        query = query.filter(
            Ticket.title.ilike(f"%{search}%") | Ticket.description.ilike(f"%{search}%")
        )

    tickets = query.order_by(Ticket.created_at.desc()).all()
    urgency_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    tickets.sort(key=lambda t: (urgency_order.get(t.urgency, 2), t.created_at))

    return render_template(
        "tickets/list.html",
        tickets=tickets,
        status_filter=status_filter,
        dept_filter=dept_filter,
        urgency_filter=urgency_filter,
        search=search,
    )


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5000)
