from datetime import date
from decimal import Decimal

from django.db import migrations

SERIES_NAME = "The Intuitive Workshop: Mindfulness, Mysticism & the Healing Arts"
SERIES_SUMMARY = (
    "A dynamic eight-week series of evenings focused on expanding your intuitive gifts. "
    "Whether you are interested in developing your psychic tool kit or exploring the "
    "fascinating world of mediumship and the healing arts, this course offers foundational "
    "support to strengthen your sixth-sense muscle."
)

WORKSHOPS = [
    {
        "slug": "winter-2027",
        "series_name": SERIES_NAME,
        "title": "Winter Session",
        "kind": "series",
        "summary": SERIES_SUMMARY,
        "schedule": "Tuesday evenings, 7:30–9 PM",
        "session_dates": "January 19th and 26th; February 2nd, 9th, 16th, and 23rd; March 2nd and 9th",
        "start_date": date(2027, 1, 19),
        "end_date": date(2027, 3, 9),
        "price": Decimal("650.00"),
        "capacity": 30,
        "registration_closes": date(2027, 1, 19),
        "accent": "violet",
        "poster": "store/img/workshops/winter.webp",
        "order": 1,
    },
    {
        "slug": "spring-2027",
        "series_name": SERIES_NAME,
        "title": "Spring Session",
        "kind": "series",
        "summary": SERIES_SUMMARY,
        "schedule": "Tuesday evenings, 7:30–9 PM",
        "session_dates": "March 23rd and 30th; April 6th, 13th, 20th, and 27th; May 4th and 11th",
        "start_date": date(2027, 3, 23),
        "end_date": date(2027, 5, 11),
        "price": Decimal("650.00"),
        "capacity": 30,
        "registration_closes": date(2027, 3, 23),
        "accent": "sage",
        "poster": "store/img/workshops/spring.webp",
        "order": 2,
    },
    {
        "slug": "private-sessions",
        "series_name": "The Intuitive Workshop",
        "title": "Private Sessions",
        "kind": "private",
        "summary": (
            "Whether you're curious about the four clairs, building your psychic tool kit, "
            "drawn to the healing arts and remote healing, or feeling called toward mediumship "
            "and connecting with loved ones who have passed, you'll work at your own pace, in a "
            "way that feels grounded, clear, and right for you."
        ),
        "schedule": "One-on-one sessions, scheduled by appointment",
        "session_dates": "",
        "start_date": None,
        "end_date": None,
        "price": None,
        "capacity": None,
        "registration_closes": None,
        "accent": "periwinkle",
        "poster": "store/img/workshops/private.webp",
        "order": 3,
    },
]


def seed_workshops(apps, schema_editor):
    Workshop = apps.get_model("store", "Workshop")
    for data in WORKSHOPS:
        Workshop.objects.update_or_create(slug=data["slug"], defaults=data)


def remove_workshops(apps, schema_editor):
    Workshop = apps.get_model("store", "Workshop")
    Workshop.objects.filter(
        slug__in=[w["slug"] for w in WORKSHOPS], registrations__isnull=True
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("store", "0005_workshop_workshopregistration"),
    ]

    operations = [
        migrations.RunPython(seed_workshops, remove_workshops),
    ]
