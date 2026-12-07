# HosteloHub Backend

**HosteloHub Backend** is a full-stack, Progressive Web App (PWA)–enabled hostel discovery, room booking, and property management platform built with Python and Flask. It powers both the student-facing portal and the administrative management dashboard using a clean, service-oriented architecture with SQLite persistence and automated AWS deployment support.

---

## ✨ Key Features

### 🎓 Student Portal (`/user`)
- **Hostel Discovery & Details:** Browse available hostels, view photo galleries, and inspect detailed property pages (`hostels.html`, `hostel-detail.html`).
- **Booking Lifecycle:** Complete room reservations (`booking.html`), view itemized booking breakdowns (`booking-detail.html`), and track booking history (`bookings.html`).
- **Digital Wallet & Referrals:** Manage wallet balances and transactions (`wallet.html`) and earn rewards through student referrals (`referral.html`).
- **Account & Wishlist Management:** User authentication (`login.html`), onboarding profile setup (`complete-profile.html`), saved properties (`wishlist.html`), profile management (`profile.html`), and account preferences (`settings.html`).

### 🛡️ Admin Dashboard (`/admin`)
- **Analytics & KPIs:** Monitor occupancy metrics, booking trends, and platform performance (`dashboard.html`, `analytics.html`).
- **Hostel & Media Management:** Create, edit, and manage hostel properties (`hostels.html`, `hostel-form.html`, `hostel-detail.html`) with structured image storage (`static/hostels/<id>/`).
- **Operations & Moderation:** Manage student accounts (`students.html`), oversee bookings (`bookings.html`), moderate property reviews (`reviews.html`), and configure system settings (`settings.html`).

### 📱 Progressive Web App (PWA) & Mobile Optimization
- **Installable Web App:** Configured with `manifest.json`, `service-worker.js`, `static/js/pwa-setup.js`, and custom app icons (`apple-touch-icon.png`, favicons).
- **Offline Support:** Dedicated offline fallback experience (`templates/offline.html`).
- **Mobile-First Styling:** Tailored responsive stylesheets (`mobile-responsive.css`, `all-pages-mobile-fix.css`, `dashboard-mobile-fixes.css`) and touch interactions (`mobile-enhancements.js`).

---

## 🏗️ Project Structure

```text
hostelo-hub-backend/
├── instance/
│   └── main_base.db                  # SQLite database instance
├── routes/
│   ├── admin.py                      # Admin routes (dashboard, hostels, bookings, analytics)
│   └── user.py                       # Student routes (auth, booking, wallet, wishlist, profile)
├── services/
│   ├── admin_dashboard.py            # Business logic & analytics aggregations for admins
│   └── user_service.py               # Student booking, wallet, referral & profile logic
├── static/
│   ├── assets/                       # Brand logos and graphics
│   ├── css/                          # Core and mobile-responsive stylesheets
│   ├── hostels/                      # Property image galleries organized by hostel ID
│   └── js/                           # Client-side scripts (PWA setup, mobile UX, user UI)
├── templates/
│   ├── admin/                        # Admin Jinja2 HTML templates (10 views)
│   ├── user/                         # Student Jinja2 HTML templates (19 views + error pages)
│   └── offline.html                  # PWA offline fallback template
├── config.ini                        # Environment & runtime configuration file
├── config.py                         # Configuration loader & Flask settings
├── deploy_aws.sh                     # Automated AWS server deployment script
├── extentions.py                     # Flask extension instances (SQLAlchemy, etc.)
├── foldertree.py                     # Utility script to generate project directory trees
├── main.py                           # Application entry point & blueprint registration
├── manifest.json                     # PWA Web App Manifest
├── models.py                         # SQLAlchemy relational database models
├── requirements.txt                  # Python package dependencies
├── seed_data.py                      # Database seeder for initial hostels and test records
└── service-worker.js                 # Service worker for caching and offline capabilities
```

---

## 🛠️ Tech Stack

- **Backend:** Python 3, Flask
- **Database & ORM:** SQLite (`instance/main_base.db`), Flask-SQLAlchemy
- **Frontend & Templating:** Jinja2, HTML5, CSS3, Vanilla JavaScript
- **PWA Capabilities:** Web App Manifest, Service Workers
- **Deployment:** Shell automation for AWS (`deploy_aws.sh`)

---

## 🚀 Local Setup & Installation

### 1. Clone the Repository
```bash
git clone [https://github.com/Rishabh-27-Devloper/hostelo-hub-backend.git](https://github.com/Rishabh-27-Devloper/hostelo-hub-backend.git)
cd hostelo-hub-backend
```

### 2. Create & Activate a Virtual Environment
```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# macOS / Linux:
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Settings
Review and update `config.ini` and `config.py` with your secret keys, database URI, and environment flags before running the server.

### 5. Seed the Database *(Optional)*
A pre-populated SQLite database is included at `instance/main_base.db`. To populate fresh initial data:
```bash
python seed_data.py
```

### 6. Run the Application
```bash
python main.py
```
The server will start locally (default: `http://127.0.0.1:5000`). Runtime logs are written to `flask.log`.

---

## ☁️ AWS Deployment

This repository includes an automated deployment script (`deploy_aws.sh`) for setting up and running the backend on an AWS EC2 instance:

```bash
chmod +x deploy_aws.sh
./deploy_aws.sh
```

---

## 📄 License

This project is licensed under the terms specified in the [LICENSE](LICENSE) file.
