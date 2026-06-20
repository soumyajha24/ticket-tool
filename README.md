# 🎫 InternalDesk — AI-Powered Internal Support Ticketing System

> A full-stack internal helpdesk tool built with Flask + Gemini AI. Employees raise tickets, agents resolve them, admins monitor everything — with AI doing the heavy lifting.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=flat-square&logo=flask)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini_AI-Flash-4285F4?style=flat-square&logo=google&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

---

## 📸 Features at a Glance

| Feature | Description |
|---|---|
| 🎫 **Full Ticket Lifecycle** | Open → In Progress → Resolved → Closed |
| 🤖 **AI Auto-Categorize** | Gemini classifies department & urgency from description |
| 🔍 **Similar Ticket Finder** | Surfaces resolved tickets before submission to reduce duplicates |
| ✍️ **AI Draft Reply** | Agents get a Gemini-generated first response with one click |
| 📊 **Analytics Dashboard** | Charts for volume trends, urgency split, department breakdown, agent performance |
| 🔔 **Real-time Notifications** | Employees notified on every status change |
| 🔐 **Role-based Access** | Employee / Agent / Admin with separate views |
| 🌙 **Premium Dark UI** | Glassmorphism, micro-animations, fully responsive |

---

## 🏗️ Tech Stack

```
Flask 3.0          → Server-rendered HTML (Jinja2 templates)
SQLite             → File-based DB, zero setup
Flask-SQLAlchemy   → ORM for models
Google Gemini AI   → Flash model (free tier) for all AI features
Chart.js (CDN)     → Analytics charts
Vanilla CSS        → Custom premium dark theme
```

---

## 📁 Project Structure

```
ticketing-tool/
├── app.py              # Flask routes & controllers
├── models.py           # User, Ticket, Comment, Notification models
├── ai.py               # Gemini: categorize / similar / draft reply
├── config.py           # DB URI + API key from .env
├── seed.py             # Demo users + 12 sample tickets
├── requirements.txt
├── .env.example        # Environment variable template
├── templates/
│   ├── base.html       # Layout: sidebar + topbar + flashes
│   ├── login.html      # Demo user switcher + email login
│   ├── analytics.html  # Admin analytics with Chart.js
│   ├── notifications.html
│   ├── employee/
│   │   ├── dashboard.html   # My tickets + stats
│   │   └── new_ticket.html  # AI-powered ticket form
│   ├── tickets/
│   │   ├── detail.html      # Full ticket view + AI draft
│   │   └── list.html        # Filterable ticket table
│   └── agent/
│       └── dashboard.html   # Agent queue + dept overview
└── static/
    └── style.css       # Premium dark theme (700+ lines)
```

---

## 🚀 Quick Start

### 1. Clone & Setup Environment

```bash
cd ticketing-tool
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and add your Gemini API key:

```env
GEMINI_API_KEY=your_key_here       # Get from https://aistudio.google.com/
SECRET_KEY=change-this-in-prod
DATABASE_URL=sqlite:///ticketing.db
```

> **Get Gemini API Key free:** https://aistudio.google.com/apikey
> Recommended model: `gemini-2.0-flash` (already configured in `ai.py`)

### 4. Seed the Database

```bash
python seed.py
```

This creates **8 demo users** and **12 sample tickets** across all departments.

### 5. Run the Application

```bash
python app.py
```

Visit → **http://localhost:5000**

---

## 👥 Demo Users (No Passwords Required)

| Name | Email | Role | Department |
|---|---|---|---|
| Alice Johnson | alice@company.com | Employee | — |
| Bob Smith | bob@company.com | Employee | — |
| Carol White | carol@company.com | Employee | — |
| David Kumar | david@company.com | Agent | IT |
| Eva Rodriguez | eva@company.com | Agent | HR |
| Frank Lee | frank@company.com | Agent | Finance |
| Grace Chen | grace@company.com | Agent | Admin |
| Admin User | admin@company.com | Admin | — |

> Click any user on the login screen to instantly switch roles — no password needed.

---

## 🤖 AI Features (Gemini Flash)

All AI calls are **button-triggered** (not on every keystroke) to respect free-tier rate limits.

### 1. 🏷️ Auto-Categorize
- Employee writes ticket title + description
- Clicks **"✨ Auto-Categorize with AI"**
- Gemini returns `{department, urgency}` as structured JSON
- Employee can accept the suggestion or change it manually

### 2. 🔍 Similar Ticket Finder
- Triggered on description blur or after categorization
- Fetches recently resolved tickets from the DB
- AI identifies semantically similar ones (or falls back to keyword matching)
- Shows resolutions so employees can self-serve

### 3. ✍️ AI Draft Reply (Agent-only)
- Agent opens a ticket and clicks **"🤖 Generate Draft"**
- Gemini reads the ticket details + similar resolved tickets
- Returns a professional, empathetic first response
- Agent can edit it or copy directly to the reply box

---

## 🎭 Role-Based Flows

### Employee Flow
```
Login → Dashboard (My Tickets) → New Ticket (AI Assist) → View Ticket → Get Notified
```

### Agent Flow
```
Login → Agent Dashboard (Dept Queue) → Assign Ticket → Update Status → AI Draft Reply → Resolve
```

### Admin Flow
```
Login → Analytics (Charts + KPIs) → All Tickets → Agent Performance
```

---

## 📊 Analytics Dashboard

- **Daily Volume Chart** — 14-day ticket creation trend (line chart)
- **Urgency Distribution** — Donut chart (Critical / High / Medium / Low)
- **Department Breakdown** — Stacked bar chart per team
- **Status per Department** — Color-coded progress bars
- **Agent Performance Table** — Resolution rate with progress indicators

---

## 🎨 UI Design Decisions

- **Dark glassmorphism theme** — `#0a0b0f` background with layered card depths
- **Color-coded urgency** — Critical pulses red, high is orange, medium is blue, low is green
- **Left-border accent** on ticket cards indicates urgency at a glance
- **Micro-animations** — `fadeIn`, `slideUp`, hover transforms for engagement
- **Inter font** for premium readability
- **Responsive sidebar** collapses on mobile

---

## 🏷️ Ticket Lifecycle

```
                    ┌─────────┐
Employee Submits ──▶│  OPEN   │
                    └────┬────┘
                         │ Agent Picks Up
                    ┌────▼──────────┐
                    │  IN PROGRESS  │
                    └────┬──────────┘
                         │ Issue Fixed
                    ┌────▼────────┐
                    │  RESOLVED   │
                    └────┬────────┘
                         │ Admin Closes
                    ┌────▼───┐
                    │ CLOSED │
                    └────────┘
```

Each status change triggers a **notification** to the employee.

---

## ⚡ Environment Variables

| Variable | Description | Required |
|---|---|---|
| `GEMINI_API_KEY` | Google AI Studio API Key | Yes (for AI features) |
| `SECRET_KEY` | Flask session encryption key | Yes |
| `DATABASE_URL` | SQLAlchemy DB URI | No (defaults to SQLite) |

---

## 🔧 Development Notes

- **AI fails gracefully** — if `GEMINI_API_KEY` is missing or API is down, the app still works without AI features
- **Rate limiting** — all AI calls are user-initiated (button clicks), not automatic
- **Session auth** — uses Flask sessions; replace with proper auth for production
- **DB** — SQLite for demo; swap `DATABASE_URL` to PostgreSQL for production

---

## 📦 requirements.txt

```
Flask==3.0.3
Flask-SQLAlchemy==3.1.1
python-dotenv==1.0.1
google-genai==0.8.0
Werkzeug==3.0.3
```

---

## 🤝 Contributing

This is an assignment prototype. For production use:
- Add proper password authentication (Flask-Login + bcrypt)
- Implement email notifications (Flask-Mail)
- Add file attachments to tickets
- Deploy with PostgreSQL + Gunicorn + Nginx

---

*Built with ❤️ using Flask + Google Gemini AI*
