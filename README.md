# MyCareer — Job & Internship Tracker

MyCareer is a Flask app that helps students keep their job and internship search organised. Create an account, track application details, and update each role as it moves through the process.

## What it does

- Register and sign in with a securely hashed password
- Add applications with company, role, status, dates, posting link, and notes
- Search applications by company or role and filter by status
- Update an application status or remove an application
- See application counts and recent activity on a personal dashboard
- Update your account name and email
- Store each user's records separately in SQLite

## Built with

Python, Flask, SQLite, Jinja templates, HTML, CSS, and JavaScript.

## Run locally

1. Clone the repository and open its folder:

   ```bash
   git clone https://github.com/NangLaungPhoung02/Mycareer.git
   cd Mycareer
   ```

2. Create and activate a virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, activate it with `.venv\\Scripts\\activate`.

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Set a private session key, then start Flask:

   ```bash
   export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
   python app.py
   ```

   In PowerShell, set it with `$env:SECRET_KEY = "your-generated-secret"`.

5. Open [http://127.0.0.1:5000](http://127.0.0.1:5000), create an account, and add an application. The SQLite database is created automatically in `instance/mycareer.sqlite3`.

## Project structure

```text
app.py
database/
  schema.sql
static/
  css/style.css
  js/script.js
templates/
  base.html
  home.html
  login.html
  register.html
  dashboard.html
  applications.html
  add_application.html
  profile.html
```

## Current scope

This version is a personal application tracker. It does not yet include a public job board, resume uploads, email notifications, or password reset. Keep `SECRET_KEY` private when deploying the app.
