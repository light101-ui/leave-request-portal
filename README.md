# Leave Request Portal

A web portal where employees apply for leave and managers approve or reject
requests. Built with Django (backend) and plain HTML/CSS (frontend).

## Features

- **Apply for leave** — pick a leave type and date range, add an optional reason.
- **Manager approval queue** — managers see all pending requests and approve/reject
  each with an optional note.
- **Leave history** — employees see all their requests with current status.
- **Overlap validation** — a new request cannot overlap the dates of an existing
  non-rejected request for the same employee. Enforced in both the model
  (`LeaveRequest.clean`) and the apply form.

## Tech

- Django 6.0, SQLite, Django's built-in auth (session login).
- Managers = users with `is_staff=True` or membership in a `Managers` group.

## Run it

```bash
# from the project root, with the virtualenv active
python manage.py migrate
python manage.py seed_demo      # creates demo accounts + sample data
python manage.py runserver
```

Then open http://127.0.0.1:8000/ and log in.

### Demo accounts (created by `seed_demo`)

| Role     | Username   | Password      |
|----------|------------|---------------|
| Manager  | `manager`  | `manager123`  |
| Employee | `employee` | `employee123` |

## Pages / routes

| URL                       | Page                  | Access            |
|---------------------------|-----------------------|-------------------|
| `/login/`                 | Log in                | Public            |
| `/`                       | My leave history      | Logged-in users   |
| `/apply/`                 | Apply for leave       | Logged-in users   |
| `/queue/`                 | Manager approval queue| Managers only     |
| `/queue/<id>/review/`     | Approve/reject (POST) | Managers only     |
| `/admin/`                 | Django admin          | Staff             |

## Tests

```bash
python manage.py test
```

Covers overlap validation (exact, partial, contained, adjacent, cross-employee,
rejected-request reuse) and the approval flow (queue access control, approve,
reject, and protection against re-deciding a settled request).
