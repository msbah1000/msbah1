GIFMIS PAYABLES MIGRATION REPAIR
================================

This patch repairs the exact migration defects found in the user's project:

1. payables/migrations/0001_initial.py was missing.
2. treasury.0001_initial depends on payables.0001_initial.
3. both Payables 0002 branches also depend on payables.0001_initial.
4. the historical 0001 already contained budget_line while
   0002_paymentvoucher_government_fields tried to add budget_line again.
5. two separate 0002 branches existed without a merge migration.

The patch therefore:
- restores an authoritative current-state payables.0001_initial;
- turns the two historical 0002 migrations into compatibility no-ops;
- adds 0003_merge_0002_branches.

IMPORTANT:
Back up db.sqlite3 and the existing payables/treasury migration folders first.

After copying, DO NOT immediately use --fake.
First run:
    python manage.py check
    python manage.py showmigrations payables
    python manage.py showmigrations treasury
    python manage.py makemigrations --check --dry-run

If the graph is clean, inspect existing migration records with:
    python -c "import sqlite3; c=sqlite3.connect('db.sqlite3'); print(c.execute(\"select app,name from django_migrations where app in ('payables','treasury') order by app,name\").fetchall())"

Then follow the ChatGPT instructions accompanying this patch.
