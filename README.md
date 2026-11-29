# KINDORA – Old Age Home Volunteer Coordination Portal
> **"Small Acts, Brighter Lives."**  
> *A 3rd Semester Computer Science & Engineering Community Project*

---

## 1. Project Overview

**Kindora** is a centralized, digital volunteer coordination platform designed to bridge the generational divide between passionate community volunteers and senior care residents in old age homes.

### The Problem It Solves
Many old age homes depend on phone calls, fragmented paper notebooks, and manual communication to manage well-meaning volunteers. This causes:
- **Unpredictable Volunteer Waves:** Overcrowded holiday visits contrasting with lonely weekdays.
- **Scheduling Conflicts & Double-Bookings:** Overlapping visitors causing resident fatigue.
- **Lost Participation Records:** Inability to track academic service hours for CSE engineering students.
- **Limited Activity Visibility:** Seniors missing out on recreational, cognitive, and musical activities tailored to their interests.

### The Kindora Solution
Kindora transforms this process through a modern web application featuring:
1. **Curated Activity Directory:** Homes publish visiting sessions with strict capacity limits across 8 categories.
2. **Automated Conflict-Free Scheduling:** An intelligent double-booking prevention engine.
3. **Multi-Role Portal:** Dedicated dashboards for Volunteers, Home Administrators, and Portal Super Administrators.
4. **Verified Participation & Hours:** Automated hour tracking, certificate generation, and CSV export.
5. **Authentic Feedback & Ratings:** 1–5 star reviews and improvement suggestions after completed visits.

---

## 2. Technology Stack

- **Backend:** Python 3.10+ & Flask 3.1
- **Database:** SQLite with SQLAlchemy ORM
- **Session Management:** Secure Flask HTTP-only session cookies
- **Password Security:** Werkzeug cryptographic hashing (`scrypt`/`pbkdf2`)
- **Frontend:** HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3.3
- **Data Visualizations:** Chart.js 4.4.2 (Interactive bar, doughnut, and combo line charts)
- **Iconography & Fonts:** Font Awesome 6.5.1, Google Fonts (*Outfit* and *Plus Jakarta Sans*)

---

## 3. Branding & Color System

Kindora is designed with a warm, emotionally welcoming, and accessible visual aesthetic:

| Color Element | Hex Code | Purpose |
| :--- | :--- | :--- |
| **Primary** | `#147D73` | Deep Teal — Stability, kindness, healthcare trust |
| **Secondary** | `#EAE3F8` | Soft Lavender — Gentle elegance, youth engagement |
| **Background** | `#FFF9F0` | Warm Cream — Welcoming, soft on eyes, humane feel |
| **Card Surfaces**| `#FFFFFF` | Clean White — Elevated cards with subtle shadows |
| **Text Dark** | `#243047` | Dark Navy — High contrast, accessible typography |
| **Accent** | `#F5B7A5` | Soft Peach — Warmth, companionship, heart |

---

## 4. User Roles & Capabilities

### Role 1: Volunteer
- Self-registration with interests (Storytelling, Music, Indoor Games, Gardening, Digital Literacy, Companionship).
- Browse, search, and filter activities by category, date, and senior home.
- Book specific activity slots or general one-on-one tea walks/companionship visits.
- Built-in conflict prevention preventing double-booking the same date and slot.
- Real-time request tracking (Pending, Approved, Rejected with reason, Completed, Cancelled).
- Cancel pending requests before confirmation.
- View upcoming confirmed schedule with coordinator contact numbers and location directions.
- View participation history with verified hours tally.
- View printable **Certificate of Appreciation**.
- Submit 1 to 5-star feedback and coordinator suggestions after completed visits.
- Internal notification inbox.

### Role 2: Old Age Home Administrator
- Manage home profile: capacity, contact person, phone number, address, and description.
- Publish, edit, and delete activities with volunteer caps and time slots.
- Manage visit requests with **One-Click Approve** (verifies and decrements open slots) or **Reject** (with reason modal).
- Mark approved visits as **Completed**, verify attendance, and credit volunteering hours.
- View volunteer directory of all citizens who visited or scheduled with the home.
- View participation logs and cumulative verified hours.
- View volunteer reviews and average satisfaction rating.

### Role 3: Portal Super Administrator
- Platform-wide dashboard with total volunteers, partner homes, activities, and hours.
- Manage all registered users: activate or deactivate accounts with a single click.
- Register and edit partner Old Age Homes.
- Monitor all activity listings across the network.
- Track all visit requests in real time.
- Chart.js reports: monthly volunteer hours vs visits, category distribution, request status pie chart.
- **CSV Data Export:** One-click download for `participation_report.csv` and `visits_report.csv`.
- System-wide volunteer feedback and testimonials monitor.

---

## 5. Demonstration Accounts

The portal comes pre-seeded with **10 sample volunteers**, **2 registered old age homes**, **8 curated activities**, active visit requests across all statuses, verified participation records, and reviews.

You can also use the **Quick Demo Login Buttons** directly on the [Login Page](http://127.0.0.1:5000/login):

| Role | Email | Password | Home / Notes |
| :--- | :--- | :--- | :--- |
| **Volunteer** | `volunteer@kindora.org` | `volunteer123` | Aarav Sharma (Active Volunteer) |
| **Home Admin** | `sunshine@kindora.org` | `admin123` | Dr. Shalini Raman (Sunshine Senior Care) |
| **Home Admin 2**| `silvercare@kindora.org`| `admin123` | Mr. Rajeshwar Rao (Silver Linings Haven) |
| **Super Admin**| `admin@kindora.org` | `admin123` | Kindora Portal Super Administrator |

*(Note: All demonstration data is clearly marked as sample data for academic presentation).*

---

## 6. Project Directory Structure

```
community/
│
├── app.py                     # Main Flask Application & Route Handlers
├── config.py                  # Configuration & SQLite Database URI
├── models.py                  # SQLAlchemy Database Models (8 Tables)
├── seed_data.py               # Database Seeder with Demonstration Records
├── test_workflows.py          # Automated Test Suite (6 Comprehensive Tests)
├── requirements.txt           # Python Dependencies
├── README.md                  # Comprehensive Documentation
│
├── instance/
│   └── kindora.db             # SQLite Relational Database
│
├── static/
│   ├── css/
│   │   └── style.css          # Custom Theme, Color Palette & Utility Styles
│   └── js/
│       └── main.js            # Frontend Interactions & Demo Quick-Fillers
│
└── templates/                 # 29 Jinja2 Templates
    ├── base.html              # Core Layout, Navigation & Footer
    ├── index.html             # Landing Page with Hero, Impact Stats & Activities
    ├── about.html             # About Kindora, Problem Statement & Values
    ├── activities.html        # Public Activity Catalog & Search Filters
    ├── activity_detail.html   # Detailed Activity Info & Slot Booking CTA
    ├── how_it_works.html      # 5-Step Process & Volunteer FAQ
    ├── contact.html           # Public Inquiry Form
    ├── login.html             # Universal Login with Quick-Fill Demo Buttons
    ├── register.html          # Volunteer Registration with Skills Selection
    ├── notifications.html     # User In-App Notifications
    ├── 404.html               # 404 Not Found Page
    ├── 500.html               # 500 Server Error Page
    │
    ├── volunteer/             # Volunteer Portal Pages
    │   ├── dashboard.html     # Summary Metrics, Hours & Upcoming Visits
    │   ├── profile.html       # Profile Details & Password Update
    │   ├── browse_activities.html # Dashboard Activity Explorer
    │   ├── book_visit.html    # Booking Form with Conflict Detection
    │   ├── my_requests.html   # Status Filtered Requests Table
    │   ├── my_schedule.html   # Confirmed Visits & Home Contact Info
    │   ├── my_participation.html # Hours History & Certificate of Appreciation
    │   └── feedback.html      # 1–5 Star Rating & Review Form
    │
    ├── home_admin/            # Old Age Home Admin Pages
    │   ├── dashboard.html     # Action Queue, Stats & Schedule
    │   ├── home_profile.html  # Facility Details & Capacity Management
    │   ├── manage_activities.html # Activities Table with Add/Edit/Delete
    │   ├── activity_form.html # Activity Creation & Slot Capacity Form
    │   ├── manage_requests.html # Approve/Reject & Complete Modal Actions
    │   ├── volunteer_list.html # Registered Volunteer Directory
    │   ├── participation_records.html # Verified Hours & Remarks Log
    │   └── feedback_list.html # Home Ratings & Volunteer Reviews
    │
    └── super_admin/           # Portal Super Administrator Pages
        ├── dashboard.html     # Analytics Trends, Charts & User Monitor
        ├── manage_users.html  # User Accounts & Deactivate/Activate Toggle
        ├── manage_homes.html  # Senior Homes Network Table
        ├── home_form.html     # Add / Edit Senior Home Form
        ├── manage_activities.html # Master Catalog of Network Activities
        ├── visit_management.html # Global Visit Requests Tracker
        ├── reports.html       # Chart.js Analytics & CSV Export Engine
        └── feedback_management.html # Global Volunteer Testimonials
```

---

## 7. How to Setup and Run Locally

### Prerequisites
- Python 3.10 or higher installed on your machine.
- VS Code or your preferred code editor.

### Step 1: Open the Project Directory
Open the terminal or PowerShell inside the project folder:
```powershell
cd "c:\Users\Manoj Kumar\OneDrive\Desktop\sameeksha\projects\community"
```

### Step 2: Install Dependencies
Install the required Python packages:
```powershell
pip install -r requirements.txt
```

### Step 3: Initialize Database (Automatic or Manual)
The database auto-initializes and seeds on first launch. If you wish to re-seed manually:
```powershell
python seed_data.py
```

### Step 4: Start the Flask Application
Run the application server:
```powershell
python app.py
```

### Step 5: Open in Web Browser
Navigate to:
```
http://127.0.0.1:5000
```

---

## 8. Verification and Automated Testing

An automated test suite covering all core requirements is included in `test_workflows.py`:
1. **Public endpoints:** Home, About, Activities, How It Works, Contact, Login, Register.
2. **Volunteer registration & authentication:** Password hashing and session handling.
3. **Visit booking & double-booking prevention:** Conflict detection engine verifying slot availability.
4. **Home admin approval workflow:** Approval, marking completed with verified hours, and volunteer feedback submission.
5. **Super admin features:** Dashboard analytics, user status toggling, and CSV exports (`participation.csv`, `visits.csv`).
6. **Role-based authorization:** Access control protecting restricted dashboards from unauthorized users.

To execute the test suite:
```powershell
python test_workflows.py
```
*Result: `6 tests ran, 0 errors, 100% passed.`*

---

## 9. Academic Project Context

- **Academic Level:** 3rd Semester Computer Science & Engineering (CSE) Community Project
- **Theme:** Social Innovation, Automation of Senior Citizen Welfare, Digital Inclusion
- **Key Engineering Concepts Demonstrated:**
  - Model-View-Controller (MVC) architectural pattern.
  - Relational Database Modeling with Foreign Keys & Cascading Deletions.
  - Secure Session Authentication & Role-Based Access Control (RBAC).
  - Business logic for scheduling conflict prevention and slot constraints.
  - Responsive, accessible mobile-friendly UI/UX design following modern standards.
  - Data analytics and CSV report generation for institutional accreditation.
