# Local Development Guide for Your Flask Website

This guide walks you through running your site locally, understanding environment setup, and planning upcoming changes.

---

## ✅ Prerequisites

- Python **3.12+** (or match Azure deployment)
- `pip`, `venv`, and optionally `conda`
- Git and GitHub (if working with CI/CD)

---

## 🛠️ Initial Setup

1. **Clone the Repository**
```bash
git clone https://github.com/your-username/your-repo.git
cd your-repo
```

2. **Create & Activate a Virtual Environment**
```bash
python -m venv .venv
.\.venv\Scripts\activate  # On PowerShell
```

3. **Install Dependencies**
```bash
pip install -r requirements.txt
```

4. **Set Environment Variables**
```bash
$env:FLASK_APP="app"
$env:FLASK_ENV="development"
```

5. **Run the Server**
```bash
flask run
```
If you encounter issues, run using Python directly:
```bash
python -m flask run
```

---

## 🌐 Database Setup & Configuration

Your database URI must be defined for SQLAlchemy to initialize properly. This project uses environment variables for both local and Azure deployment.

### 🔐 Local Setup
Your `.env` file should include a working connection string. Example:
```env
APPSETTING_SQL_CONNECTION_STRING='mssql+pyodbc://Matthew:your_password@localhost\SQLEXPRESS/omnipedia?driver=ODBC+Driver+17+for+SQL+Server'
```

> This file is ignored by Git and values are set manually in Azure for live deployment.

### 🔐 Azure Portal Setup
In Azure App Services → **Configuration**, confirm:
- `APPSETTING_SQL_CONNECTION_STRING` (used in app init)
- `AZURE_SQL_CONNECTION_STRING` (production fallback)

The application loads the environment variable directly; `config.py` is not used. If a config file is introduced later, consider:
```python
import os
SQLALCHEMY_DATABASE_URI = os.environ.get("APPSETTING_SQL_CONNECTION_STRING") or os.environ.get("AZURE_SQL_CONNECTION_STRING")
```

> Currently, `config.py` is unused and safe to delete unless repurposed.

---

## 🧱 Plans for Rebuild

### Style & UI:
- Redesign CSS files from scratch
- Use **TailwindCSS** for layout and chat interface
- Build robust **light/dark mode** with at least **6+ color variants**

### Chat System:
- Repurpose SQL database for logging chat history and subscribers
- Simplify blob/document logic in favor of pure HTML templates

### Mailing List:
- Retool existing mail server for quarterly newsletter subscribers only

### Content Structure:
- Restructure content schema to: `Subject > Topic > Subtopic > Page`
- `Subject` = textbook, `Topic` = chapter, `Subtopic` = concept, `Page` = lesson/demo/quiz/etc.

---

## 🧹 Cleanup & Restart Strategy

If you encounter problems:
- Check Python version (`python --version`)
- Recreate the virtual environment
- Confirm `.env` file values are correct
- Clear `__pycache__` and old `.db` files if needed

To do a full refresh:
```bash
Remove-Item -Recurse -Force .venv
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

---

## 🧠 Notes
- GitHub Actions automatically deploys when you push to `main`
- Tailwind will be added during rebuild (setup instructions TBD)
- Static HTML will replace blob-backed content management
- Future version will use **manual HTML routing + index scripting**
- Consider pinning dependencies in `requirements.txt` after each successful deploy

---

Last updated: April 2025

