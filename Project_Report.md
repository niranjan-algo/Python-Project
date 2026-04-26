# CareerSphere: AI-Powered Professional Ecosystem
## Comprehensive Project Report & Documentation

### 1. Executive Summary
CareerSphere is a next-generation professional networking platform that leverages Artificial Intelligence and Natural Language Processing (NLP) to bridge the gap between candidates and opportunities. Unlike traditional platforms, it provides a dedicated **Command Center** for administrators and a highly personalized **Trajectory Dashboard** for users, ensuring a premium, data-driven experience.

---

### 2. Core Features & Capabilities

#### 🤖 AI-Driven Intelligence
- **NLP Resume Parsing**: Automatically extracts technical skills and professional history from PDF resumes using SpaCy and keyword extraction.
- **Match Analysis**: Uses a **Cosine Similarity Matrix** to compare user skill vectors against job requirements, providing a percentage-based compatibility score.
- **Skill Gap Identification**: Dynamically identifies missing expertise for specific roles, providing users with a "Trajectory Blueprint" for career growth.

#### 🏢 Professional Networking (The Social Layer)
- **Dynamic Feed**: A tailored content stream where users share insights, with AJAX-powered real-time Likes and nested Comments.
- **Smart Connections**: Recommends peers based on industry alignment and skill overlap.
- **Real-Time Messaging**: Built on **Socket.IO**, enabling instant communication between professionals.

#### 🛡️ Administrative Command Center (The "Root" Portal)
- **Role-Based Separation**: A premium entry portal distinguishes between "Professional Entry" and "Administrative Access."
- **System Auditing**: A live `SystemLog` engine records every critical action (User joins, job deployments, moderation actions) for full transparency.
- **Asset Management**: Full CRUD capabilities for Companies and Jobs directly from the dark-themed command interface.
- **Job Application Review**: Admins can review cover letters and profiles, providing professional "Accept/Decline" feedback.

---

### 3. Technical Architecture

| Layer | Technology |
| :--- | :--- |
| **Backend** | Python / Flask |
| **Database** | SQLite (SQLAlchemy ORM) |
| **Real-time** | Flask-SocketIO (WebSockets) |
| **NLP/AI** | SpaCy, Scikit-learn (TfidfVectorizer), NumPy |
| **Frontend** | Jinja2, Bootstrap 5, Vanilla CSS (Premium Glassmorphism) |
| **Auth** | Flask-Login, Bcrypt Encryption |

---

### 4. Database Schema Overview
- **User**: Core profile, skills (AI-extracted), bio, and role.
- **Job / Company**: Job specifications and corporate entities.
- **Post / Comment / Like**: Social interaction data.
- **JobApplication**: Link between Users and Jobs with status (Pending/Accepted/Declined).
- **SystemLog / LoginHistory**: Security and audit trails.
- **Message / Connection**: Relationship and communication data.

---

### 5. Implementation Highlights
- **Role-Based Security**: Implemented a custom `@admin_required` decorator to prevent unauthorized access to sensitive routes.
- **Asynchronous UI**: Used Fetch API and Socket.IO to ensure the feed and messaging feel "alive" without page refreshes.
- **Responsive Design**: Mobile-first approach using a professional sidebar-based layout with a "Midnight Blue & Gold" theme for admins and "Professional Blue" for users.

---

### 6. Deployment & Usage
- **Server**: Flask Development Server (with SocketIO support).
- **Initialization**: Automated database seeding (`seed_db`) creates a ready-to-use environment with pre-populated AI data.
- **Access**: 
  - **User Entry**: `/` -> Professional Login.
  - **Admin Entry**: `/` -> Administrative Access.

---
**Project Status**: Production Ready (Development Phase Complete)
**Architect**: Antigravity AI Project Team
