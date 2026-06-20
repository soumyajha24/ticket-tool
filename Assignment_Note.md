# Assignment | Intern, AI Product Engineer
**Internal Ticketing Tool with AI Layer**

## 1. Overview of the Build
The project is a full-stack Internal Support Ticketing Tool designed to streamline how employees raise, track, and resolve issues across four core departments: IT, HR, Finance, and Admin. 

The application supports a complete ticket lifecycle (Open → In Progress → Resolved → Closed) and features role-based access control with tailored dashboards for Employees, Support Agents, and Administrators. To enhance efficiency, an AI layer has been integrated to assist both employees (during ticket creation) and agents (during resolution), significantly reducing manual triage time and repetitive responses.

## 2. Core Architecture Walkthrough
The architecture follows a classic, robust Model-View-Controller (MVC) pattern adapted for server-side rendering, ensuring maximum speed of development and high performance without the overhead of client-side build steps.

- **Frontend (View):** Built using **Jinja2 Templates** and pure **HTML5/Vanilla CSS**. A custom premium dark-mode UI was developed from scratch to provide a modern, glassmorphic aesthetic. **Chart.js** (via CDN) is used for rendering dynamic analytics dashboards.
- **Backend (Controller):** Powered by **Flask**, handling routing, session management, and business logic. It provides a REST-like structure for the AI endpoints.
- **Database (Model):** **SQLite** combined with **Flask-SQLAlchemy**. This file-based database ensures zero-setup configuration for evaluators, while the ORM allows for complex relational queries (Users, Tickets, Comments, Notifications).
- **AI Layer:** Integrated via the **Google GenAI SDK**, utilizing the `gemini-2.0-flash` model. The AI logic is encapsulated in a dedicated `ai.py` module, keeping the core application logic clean.

## 3. Tools and LLMs Used
- **LLM:** **Google Gemini (gemini-2.0-flash)**. Selected for its generous free tier, extremely low latency, and excellent instruction-following capabilities (especially for returning strict JSON for categorization).
- **Backend Framework:** **Flask (Python 3.10+)**. Chosen for its lightweight nature, allowing for rapid prototyping in a 1-day timeframe.
- **Database:** **SQLite**. Chosen for immediate out-of-the-box functionality without requiring Docker or external database servers.
- **Analytics:** **Chart.js**. A lightweight, dependency-free charting library that easily integrates into Jinja templates.

## 4. Significant Technical & Design Decisions

### A. Button-Triggered AI (Rate-Limit Conscious)
Instead of running AI inference on every keystroke or background event, the AI features (Auto-Categorization, Similar Tickets, and Draft Reply) are explicitly triggered via buttons. 
*Reasoning:* This respects free-tier API rate limits, gives the user control over when they want AI assistance, and prevents unexpected latency in the UI.

### B. Server-Side Rendering (SSR) over Single Page Application (SPA)
I opted for Flask + Jinja2 rather than a React/Next.js frontend.
*Reasoning:* For a fast-turnaround assignment, SSR eliminates Node.js build steps, CORS issues, and complex state management, while still delivering a highly responsive application. It ensures the evaluator can simply run `python app.py` and have the entire app working instantly.

### C. Demo Role-Switcher
A "Switch Role" feature is prominently placed on the login and sidebar screens, allowing instant switching between Employee, Agent, and Admin accounts.
*Reasoning:* Evaluators do not have time to register multiple accounts, verify emails, or remember passwords. The role switcher removes all friction from testing the cross-user lifecycle.

### D. Custom Premium Dark UI
Instead of relying on standard component libraries (like Bootstrap or standard Tailwind), I wrote a custom CSS framework utilizing modern CSS variables, flexbox/grid, and micro-animations.
*Reasoning:* To demonstrate strong design-thinking and a focus on user experience. The interface feels premium, reducing cognitive load through color-coded urgency badges and a clean spatial hierarchy.

---

## 5. AI Layer Features Demonstrated
1. **Auto-Categorize:** Parses the employee's unstructured description and returns a strict JSON object mapping the issue to the correct Department and Urgency Level.
2. **Similar Ticket Finder:** Queries the database for previously resolved tickets in the same department and uses semantic comparison to surface solutions *before* the user submits a new ticket.
3. **Agent Draft Reply:** Synthesizes the current ticket context with past resolution data to generate a warm, professional, and actionable first response for the support agent.
