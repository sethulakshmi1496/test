# Appointment Booking System

This is a backend API project I built for managing appointment slots at a service center. Think of places like a hospital, vehicle service center, or a government office where customers need to book time slots in advance. The system handles things like slot capacity, queue numbers, and cancellations.

Built with Django and Django REST Framework, uses MySQL as the database, and JWT for authentication.

---

## What this does

- Customers can register, log in, browse available services and slots, book a slot, and cancel if needed
- Admins can create services and slots, manage all bookings, see the daily queue, and view basic stats on a dashboard
- The system automatically assigns queue numbers when a booking is made
- Overbooking is prevented — even if two users try to book the last slot at the exact same time

---

## Tech used

- Python 3.x / Django 4.2
- Django REST Framework
- MySQL (via mysqlclient)
- JWT auth via `djangorestframework-simplejwt`
- `django-filter` for filtering querysets
- `django-environ` for environment variable management

---

## Setting it up locally

### Prerequisites

- Python 3.9 or higher
- MySQL running locally
- pip

### 1. Clone and enter the project

```bash
git clone <repo-url>
cd appointment_system
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up your .env file

Copy the example file and fill in your details:

```bash
cp .env.example .env
```

Open `.env` and update these values:

```
SECRET_KEY=put-a-long-random-string-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=appointment_db
DB_USER=root
DB_PASSWORD=your_password
DB_HOST=localhost
DB_PORT=3306
```

### 5. Create the database

Log into MySQL and run:

```sql
CREATE DATABASE appointment_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 6. Run migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 7. Create an admin user

```bash
python manage.py createsuperuser
```

Enter your email, name, and password when prompted. This account will have the admin role.

### 8. Start the server

```bash
python manage.py runserver
```

Server will be at `http://127.0.0.1:8000/`

---

## Testing with Postman

Import `postman_collection.json` into Postman. It has all the endpoints ready to use with example request bodies.

The Register and Login requests have a small test script that automatically saves the JWT token to a collection variable, so you don't have to copy-paste it manually.

Django admin panel is at `http://127.0.0.1:8000/admin/`

---

## API Endpoints

### Auth

| Method | URL | Who can use it |
|--------|-----|----------------|
| POST | `/api/auth/register/` | Anyone |
| POST | `/api/auth/login/` | Anyone |
| POST | `/api/auth/token/refresh/` | Anyone |

### Services

| Method | URL | Who can use it |
|--------|-----|----------------|
| GET | `/api/services/` | Anyone |
| POST | `/api/admin/services/` | Admin only |
| PATCH | `/api/admin/services/{id}/` | Admin only |

### Slots

| Method | URL | Who can use it |
|--------|-----|----------------|
| POST | `/api/admin/slots/` | Admin only |
| GET | `/api/services/{id}/available-slots/` | Logged in users |

You can filter slots by date: `?date=2026-07-15`  
Pagination also works: `?page=2`

### Bookings

| Method | URL | Who can use it |
|--------|-----|----------------|
| POST | `/api/bookings/` | Customers |
| GET | `/api/bookings/my/` | Customers (own bookings only) |
| GET | `/api/bookings/{id}/` | Owner or admin |
| POST | `/api/bookings/{id}/cancel/` | Owner or admin |

### Admin

| Method | URL | Notes |
|--------|-----|-------|
| GET | `/api/admin/bookings/` | Filter by `?status=CONFIRMED&date=2026-07-15` |
| GET | `/api/admin/queue/?date=2026-07-15` | Ordered by queue number |
| GET | `/api/admin/dashboard/` | Today's stats + most booked service + busiest slot |

---

## How concurrency is handled

This was the trickiest part to get right. The problem: if two customers book the last available slot at the same time, both requests might pass the capacity check before either one creates a booking — resulting in overbooking.

To fix this, inside `BookingService.create_booking()` in `apps/bookings/services.py`:

```python
with transaction.atomic():
    slot = AppointmentSlot.objects.select_for_update().get(pk=slot_id)
    confirmed_count = slot.bookings.filter(status='CONFIRMED').count()
    if confirmed_count >= slot.capacity:
        raise ValidationError("This slot is fully booked.")
    queue_number = confirmed_count + 1
    Booking.objects.create(...)
```

`select_for_update()` puts a row-level lock on the slot record. So when two requests come in at the same time, MySQL makes the second one wait until the first transaction finishes. By the time the second request checks capacity, it sees the updated count and correctly gets rejected if the slot is now full.

There's also a `unique_together` constraint on `(customer, slot)` in the Booking model as a backup — just in case something slips through.

---

## Business rules

A few rules are enforced at the service layer (not just in the view):

- Can't book a slot that's in the past
- Can't book a slot that's inactive or belongs to an inactive service
- Can't book the same slot twice
- Can't book when the slot is full
- Queue numbers are assigned automatically based on current confirmed bookings
- Cancelling a booking frees up that slot for someone else
- Can't cancel a booking that's already COMPLETED
- Customers can only cancel their own bookings
- Admins can cancel any booking

---

## Project structure

```
appointment_system/
├── appointment_system/
│   ├── settings.py        # config, reads from .env
│   ├── urls.py
│   └── wsgi.py
├── apps/
│   ├── accounts/          # custom user model, auth, permissions
│   ├── services/          # Service and AppointmentSlot models
│   └── bookings/          # Booking model, business logic, views
├── manage.py
├── requirements.txt
├── .env.example
└── README.md
```

Business logic lives in `apps/bookings/services.py` — the views just call into that and return the response. Kept the views thin on purpose.
