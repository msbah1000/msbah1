# GIFMIS Production Deployment Notes

Recommended production stack:
- Ubuntu LTS or equivalent hardened Linux
- Python 3.12+
- PostgreSQL 16+
- Gunicorn
- Nginx
- Redis for sessions/cache and background jobs
- TLS/HTTPS only
- Centralized logs and monitoring
- Encrypted backups
- Separate application, database and backup roles
- Secrets injected via environment or vault; never committed to source control

Django hardening checklist:
- DEBUG=False
- Strong SECRET_KEY
- Secure cookies
- HSTS after TLS validation
- CSRF trusted origins configured
- Restrictive ALLOWED_HOSTS
- PostgreSQL instead of SQLite
- Database least-privilege role
- Scheduled backups and tested restores
- OS and dependency patching
- MFA for privileged users
- Separate maker/checker/approver accounts
