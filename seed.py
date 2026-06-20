"""
Seed demo users and sample tickets for demonstration.
Run: python seed.py
"""
from app import app, db
from models import User, Ticket, Comment, Notification
from datetime import datetime, timedelta
import random

SAMPLE_TICKETS = [
    {
        "title": "Cannot access VPN from home",
        "description": "I'm unable to connect to the company VPN since this morning. I get an 'Authentication Failed' error even though my password hasn't changed. This is blocking my work entirely as I work remotely full-time.",
        "department": "IT",
        "urgency": "high",
        "status": "resolved",
    },
    {
        "title": "Laptop running extremely slow",
        "description": "My work laptop (Dell Latitude) has been extremely slow for the past week. Applications take 5+ minutes to open and it freezes frequently. I have tried restarting multiple times.",
        "department": "IT",
        "urgency": "medium",
        "status": "resolved",
    },
    {
        "title": "Payslip not received for May",
        "description": "I haven't received my payslip for the month of May. My colleagues have received theirs. Please look into this urgently as I need it for a loan application.",
        "department": "HR",
        "urgency": "high",
        "status": "resolved",
    },
    {
        "title": "Leave balance showing incorrect",
        "description": "My leave balance in the HR portal shows 5 days but I should have 12 days remaining. I took 3 days leave in January and 2 days in March, starting with 20 days.",
        "department": "HR",
        "urgency": "medium",
        "status": "resolved",
    },
    {
        "title": "Reimbursement pending for 45 days",
        "description": "I submitted a travel reimbursement claim of ₹12,500 on April 5th (Claim ID: RE2024045) but haven't received the payment yet. The SLA is 30 days. Please expedite.",
        "department": "Finance",
        "urgency": "high",
        "status": "resolved",
    },
    {
        "title": "Office printer not working",
        "description": "The shared printer on Floor 3 (near pantry) is showing 'Paper Jam' error but there is no paper stuck inside. Multiple people are affected and urgent documents need printing.",
        "department": "Admin",
        "urgency": "medium",
        "status": "resolved",
    },
    {
        "title": "Email not syncing on mobile",
        "description": "My corporate email is not syncing on my iPhone. I stopped receiving emails on my phone 2 days ago. I can access emails fine on desktop Outlook.",
        "department": "IT",
        "urgency": "medium",
        "status": "in_progress",
    },
    {
        "title": "New employee onboarding access",
        "description": "I joined on June 1st but still don't have access to: Jira, Confluence, Slack (some channels), and the internal Wiki. My manager is John Smith from the Engineering team.",
        "department": "IT",
        "urgency": "high",
        "status": "in_progress",
    },
    {
        "title": "AC not working in meeting room B",
        "description": "The air conditioning in Meeting Room B on Floor 2 has not been working for 3 days. The room temperature is extremely high making it unusable for meetings.",
        "department": "Admin",
        "urgency": "medium",
        "status": "open",
    },
    {
        "title": "Invoice approval taking too long",
        "description": "Vendor invoice #INV-2024-789 for ₹45,000 has been pending approval for 3 weeks. The vendor is threatening to stop services. This needs immediate escalation.",
        "department": "Finance",
        "urgency": "critical",
        "status": "open",
    },
    {
        "title": "Need ergonomic chair",
        "description": "I have a doctor's note recommending an ergonomic chair due to lower back problems. I would like to request a replacement chair for my workstation on Floor 4, Desk 23.",
        "department": "Admin",
        "urgency": "low",
        "status": "open",
    },
    {
        "title": "Password reset for SAP system",
        "description": "I got locked out of the SAP ERP system after entering wrong password 3 times. I need my password reset urgently as month-end closing reports are due today.",
        "department": "IT",
        "urgency": "critical",
        "status": "open",
    },
]

RESOLUTIONS = [
    "Issue resolved by resetting VPN credentials and clearing cached tokens.",
    "Replaced the HDD with SSD and upgraded RAM. Performance issues resolved.",
    "Payslip was stuck due to a system error. Manually processed and sent via email.",
    "Leave balance corrected after audit. System has been updated.",
    "Reimbursement processed. Amount credited to bank account.",
    "Printer firmware updated and paper path cleared. Working normally.",
]


def seed():
    with app.app_context():
        db.drop_all()
        db.create_all()

        # ── Create Users ──────────────────────────────────────────────────────
        users = [
            User(name="Alice Johnson", email="alice@company.com", role="employee",
                 department=None, avatar_initials="AJ"),
            User(name="Bob Smith", email="bob@company.com", role="employee",
                 department=None, avatar_initials="BS"),
            User(name="Carol White", email="carol@company.com", role="employee",
                 department=None, avatar_initials="CW"),
            User(name="David Kumar", email="david@company.com", role="agent",
                 department="IT", avatar_initials="DK"),
            User(name="Eva Rodriguez", email="eva@company.com", role="agent",
                 department="HR", avatar_initials="ER"),
            User(name="Frank Lee", email="frank@company.com", role="agent",
                 department="Finance", avatar_initials="FL"),
            User(name="Grace Chen", email="grace@company.com", role="agent",
                 department="Admin", avatar_initials="GC"),
            User(name="Admin User", email="admin@company.com", role="admin",
                 department=None, avatar_initials="AU"),
        ]
        db.session.add_all(users)
        db.session.commit()

        employees = [u for u in users if u.role == "employee"]
        agents = {
            "IT": next(u for u in users if u.department == "IT"),
            "HR": next(u for u in users if u.department == "HR"),
            "Finance": next(u for u in users if u.department == "Finance"),
            "Admin": next(u for u in users if u.department == "Admin"),
        }

        # ── Create Tickets ────────────────────────────────────────────────────
        for i, tdata in enumerate(SAMPLE_TICKETS):
            emp = employees[i % len(employees)]
            dept = tdata["department"]
            assigned_agent = agents.get(dept)
            days_ago = random.randint(1, 30)
            created = datetime.utcnow() - timedelta(days=days_ago)
            resolved_at = None
            if tdata["status"] == "resolved":
                resolved_at = created + timedelta(days=random.randint(1, 5))

            ticket = Ticket(
                title=tdata["title"],
                description=tdata["description"],
                department=dept,
                urgency=tdata["urgency"],
                status=tdata["status"],
                employee_id=emp.id,
                agent_id=assigned_agent.id if tdata["status"] != "open" else None,
                created_at=created,
                updated_at=created,
                resolved_at=resolved_at,
            )
            db.session.add(ticket)
            db.session.commit()

            # Add resolution comment for resolved tickets
            if tdata["status"] == "resolved":
                res_idx = i % len(RESOLUTIONS)
                comment = Comment(
                    content=RESOLUTIONS[res_idx],
                    is_internal=False,
                    ticket_id=ticket.id,
                    author_id=assigned_agent.id,
                    created_at=resolved_at,
                )
                db.session.add(comment)

                # Employee reply
                reply = Comment(
                    content="Thank you for the quick resolution! The issue is now fixed.",
                    is_internal=False,
                    ticket_id=ticket.id,
                    author_id=emp.id,
                    created_at=resolved_at + timedelta(hours=1),
                )
                db.session.add(reply)

            elif tdata["status"] == "in_progress":
                comment = Comment(
                    content="We have received your ticket and are actively working on it. We will keep you updated.",
                    is_internal=False,
                    ticket_id=ticket.id,
                    author_id=assigned_agent.id,
                    created_at=created + timedelta(hours=2),
                )
                db.session.add(comment)

                notif = Notification(
                    message=f"Your ticket '{ticket.title[:40]}...' is now In Progress",
                    user_id=emp.id,
                    ticket_id=ticket.id,
                    is_read=False,
                    link=f"/tickets/{ticket.id}",
                    created_at=created + timedelta(hours=2),
                )
                db.session.add(notif)

        db.session.commit()
        print("[OK] Database seeded successfully!")
        print(f"   Users   : {len(users)} created")
        print(f"   Tickets : {len(SAMPLE_TICKETS)} created")
        print("\nDemo credentials (role switcher - no actual password):")
        print("  Employee : alice@company.com")
        print("  Agent    : david@company.com (IT), eva@company.com (HR)")
        print("  Admin    : admin@company.com")


if __name__ == "__main__":
    seed()
