from datetime import timedelta
from decimal import Decimal
from smtplib import SMTPServerDisconnected
from unittest.mock import patch

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from main.models import Subscriber

from .forms import WorkshopRegistrationForm
from .models import Workshop, WorkshopRegistration


def make_series(**overrides) -> Workshop:
    today = timezone.localdate()
    data = {
        "series_name": "The Intuitive Workshop: Test Series",
        "title": "Test Session",
        "slug": "test-session",
        "kind": "series",
        "summary": "A test series.",
        "schedule": "Tuesday evenings, 7:30–9 PM",
        "start_date": today + timedelta(days=14),
        "end_date": today + timedelta(days=63),
        "price": Decimal("650.00"),
        "capacity": 30,
        "registration_closes": today + timedelta(days=14),
        "accent": "violet",
    }
    data.update(overrides)
    return Workshop.objects.create(**data)


def make_private() -> Workshop:
    return Workshop.objects.create(
        series_name="The Intuitive Workshop",
        title="Test Private Sessions",
        slug="test-private",
        kind="private",
        summary="One-on-one.",
        accent="periwinkle",
    )


def registration_data(workshop: Workshop, **overrides) -> dict:
    data = {
        "workshop": workshop.pk,
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": "ada@example.com",
        "phone": "206-555-0100",
        "message": "",
        "is_18_or_older": "on",
        "website": "",
    }
    data.update(overrides)
    return data


class WorkshopModelTests(TestCase):
    def test_is_open_until_registration_closes_inclusive(self):
        workshop = make_series(registration_closes=timezone.localdate())
        self.assertTrue(workshop.is_open)

    def test_closed_after_registration_closes(self):
        workshop = make_series(
            registration_closes=timezone.localdate() - timedelta(days=1)
        )
        self.assertTrue(workshop.is_closed)
        self.assertFalse(workshop.is_open)

    def test_full_ignores_cancelled_registrations(self):
        workshop = make_series(capacity=1)
        reg = WorkshopRegistration.objects.create(
            workshop=workshop, first_name="A", last_name="B",
            email="a@example.com", phone="1", is_18_or_older=True,
        )
        self.assertTrue(workshop.is_full)
        reg.is_cancelled = True
        reg.save()
        self.assertFalse(workshop.is_full)

    def test_amount_due_for_private_session_types(self):
        workshop = make_private()
        reg = WorkshopRegistration(workshop=workshop, private_session_type="intake")
        self.assertEqual(reg.amount_due, Decimal("75.00"))
        reg.private_session_type = "private"
        self.assertEqual(reg.amount_due, Decimal("175.00"))

    def test_venmo_url_includes_amount_and_note(self):
        workshop = make_series()
        reg = WorkshopRegistration(workshop=workshop, first_name="Ada", last_name="Lovelace")
        self.assertIn("venmo.com/Krystene-DuMaurier", reg.venmo_url)
        self.assertIn("amount=650.00", reg.venmo_url)
        self.assertIn("Ada+Lovelace", reg.venmo_url)


class WorkshopRegistrationFormTests(TestCase):
    def test_valid_series_registration(self):
        form = WorkshopRegistrationForm(data=registration_data(make_series()))
        self.assertTrue(form.is_valid(), form.errors)

    def test_requires_18_or_older(self):
        data = registration_data(make_series())
        data.pop("is_18_or_older")
        form = WorkshopRegistrationForm(data=data)
        self.assertFalse(form.is_valid())
        self.assertIn("is_18_or_older", form.errors)

    def test_rejects_closed_workshop(self):
        workshop = make_series(
            registration_closes=timezone.localdate() - timedelta(days=1)
        )
        form = WorkshopRegistrationForm(data=registration_data(workshop))
        self.assertFalse(form.is_valid())
        self.assertIn("workshop", form.errors)

    def test_rejects_full_workshop(self):
        workshop = make_series(capacity=1)
        WorkshopRegistration.objects.create(
            workshop=workshop, first_name="A", last_name="B",
            email="a@example.com", phone="1", is_18_or_older=True,
        )
        form = WorkshopRegistrationForm(data=registration_data(workshop))
        self.assertFalse(form.is_valid())
        self.assertIn("workshop", form.errors)

    def test_private_requires_session_type(self):
        form = WorkshopRegistrationForm(data=registration_data(make_private()))
        self.assertFalse(form.is_valid())
        self.assertIn("private_session_type", form.errors)

    def test_series_clears_private_session_type(self):
        form = WorkshopRegistrationForm(
            data=registration_data(make_series(), private_session_type="private")
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["private_session_type"], "")

    def test_rejects_honeypot(self):
        form = WorkshopRegistrationForm(
            data=registration_data(make_series(), website="http://spam.example")
        )
        self.assertFalse(form.is_valid())


# Plain static storage so page renders don't depend on a collectstatic manifest
@override_settings(
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }
)
class WorkshopViewTests(TestCase):
    def test_list_page_renders_workshops(self):
        make_series()
        response = self.client.get(reverse("store:workshop_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "store/workshops/workshop_list.html")
        self.assertContains(response, "Test Session")
        self.assertContains(response, "Must be 18 years or older to participate.")

    def test_query_string_preselects_workshop(self):
        workshop = make_series()
        response = self.client.get(
            reverse("store:workshop_list"), {"workshop": workshop.slug}
        )
        self.assertEqual(response.context["form"].initial["workshop"], workshop)

    def test_registration_saves_emails_and_redirects(self):
        workshop = make_series()
        response = self.client.post(
            reverse("store:workshop_list"), registration_data(workshop)
        )
        registration = WorkshopRegistration.objects.get()
        self.assertRedirects(
            response,
            reverse("store:workshop_registered", args=[registration.confirmation_token]),
        )
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[1].to, ["ada@example.com"])
        self.assertFalse(Subscriber.objects.exists())

    def test_email_failure_still_reaches_payment_page(self):
        workshop = make_series()
        with patch(
            "store.views.send_form_email",
            side_effect=SMTPServerDisconnected("Connection unexpectedly closed"),
        ), self.assertLogs("store.views", level="ERROR"):
            response = self.client.post(
                reverse("store:workshop_list"), registration_data(workshop)
            )
        registration = WorkshopRegistration.objects.get()
        self.assertRedirects(
            response,
            reverse("store:workshop_registered", args=[registration.confirmation_token]),
        )

    def test_newsletter_opt_in_subscribes_and_reactivates(self):
        Subscriber.objects.create(email="ada@example.com", is_active=False)
        self.client.post(
            reverse("store:workshop_list"),
            registration_data(make_series(), subscribe_newsletter="on"),
        )
        self.assertTrue(Subscriber.objects.get(email="ada@example.com").is_active)

    def test_invalid_post_rerenders_with_errors(self):
        data = registration_data(make_series())
        data.pop("is_18_or_older")
        response = self.client.post(reverse("store:workshop_list"), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(WorkshopRegistration.objects.exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_success_page_shows_amount_and_venmo(self):
        registration = WorkshopRegistration.objects.create(
            workshop=make_private(), private_session_type="intake",
            first_name="Ada", last_name="Lovelace", email="ada@example.com",
            phone="1", is_18_or_older=True,
        )
        response = self.client.get(
            reverse("store:workshop_registered", args=[registration.confirmation_token])
        )
        self.assertContains(response, "$75")
        self.assertContains(response, "venmo.com/Krystene-DuMaurier")

    def test_workshops_route_not_caught_by_service_slug(self):
        response = self.client.get("/services/workshops/")
        self.assertEqual(response.resolver_match.url_name, "workshop_list")
