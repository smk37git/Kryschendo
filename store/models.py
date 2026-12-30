import uuid
from decimal import Decimal
from urllib.parse import urlencode

from django.db import models
from django.utils import timezone

VENMO_USERNAME = "Krystene-DuMaurier"


class ServiceCategory(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ["order"]
        verbose_name_plural = "service categories"

    def __str__(self):
        return self.name


class Service(models.Model):
    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="services",
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "title"]

    def __str__(self):
        return self.title


class Review(models.Model):
    CATEGORY_CHOICES = [
        ("healing", "Kundalini Transmissions, Soul Clearings & Intuitive Sessions"),
        ("intuitive", "Intuitive Session Reviews"),
    ]

    service = models.ForeignKey(
        Service,
        on_delete=models.CASCADE,
        related_name="reviews",
        null=True,
        blank=True,
    )
    category = models.CharField(
        max_length=20, choices=CATEGORY_CHOICES, default="healing", blank=True
    )
    author_name = models.CharField(max_length=100)
    rating = models.PositiveSmallIntegerField(
        default=5, choices=[(i, i) for i in range(1, 6)]
    )
    body = models.TextField()
    is_approved = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "-created_at"]

    def __str__(self):
        return f"{self.author_name} — {self.rating}/5"


class ConsentSubmission(models.Model):
    FORM_TYPE_CHOICES = [
        ("kundalini", "Remote Healings: Kundalini Energy Transmission"),
        ("spirit_rescue", "Mediumship: Spirit Rescue"),
        ("intuitive", "Intuitive Session"),
    ]

    form_type = models.CharField(max_length=20, choices=FORM_TYPE_CHOICES)
    client_name = models.CharField(max_length=200)
    session_date = models.DateField()
    location_or_platform = models.CharField(max_length=200)
    agrees_to_terms = models.BooleanField(default=False)
    typed_signature = models.CharField(max_length=200)
    date_signed = models.DateField()

    guardian_name = models.CharField(max_length=200, blank=True)
    guardian_signature = models.CharField(max_length=200, blank=True)
    guardian_date_signed = models.DateField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "consent submission"
        verbose_name_plural = "consent submissions"

    def __str__(self) -> str:
        return f"{self.get_form_type_display()} — {self.client_name} ({self.date_signed})"


class BookingRequest(models.Model):
    FORMAT_CHOICES = [
        ("zoom", "Zoom (Remote)"),
        ("in_person", "In-Person (Seattle)"),
        ("phone", "Phone / FaceTime"),
    ]

    name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    service_type = models.ForeignKey(
        Service,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="booking_requests",
    )
    preferred_format = models.CharField(max_length=20, choices=FORMAT_CHOICES)
    preferred_datetime = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Preferred date and time for the session",
    )
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_confirmed = models.BooleanField(default=False)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "booking request"
        verbose_name_plural = "booking requests"

    def __str__(self) -> str:
        return f"{self.name} — {self.service_type or 'General'} ({self.created_at:%Y-%m-%d})"


class Workshop(models.Model):
    KIND_CHOICES = [
        ("series", "Workshop Series"),
        ("private", "Private Sessions"),
    ]
    ACCENT_CHOICES = [
        ("violet", "Violet (Winter poster)"),
        ("sage", "Sage (Spring poster)"),
        ("periwinkle", "Periwinkle (Private Sessions poster)"),
    ]

    series_name = models.CharField(max_length=200)
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default="series")
    summary = models.TextField()
    schedule = models.CharField(max_length=200, blank=True)
    session_dates = models.TextField(blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    capacity = models.PositiveIntegerField(null=True, blank=True)
    registration_closes = models.DateField(
        null=True,
        blank=True,
        help_text="Last day registration is accepted (inclusive).",
    )
    accent = models.CharField(max_length=20, choices=ACCENT_CHOICES, default="violet")
    poster = models.CharField(
        max_length=200,
        blank=True,
        help_text="Static path to the poster image, e.g. store/img/workshops/winter.webp",
    )
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "start_date"]

    def __str__(self) -> str:
        return f"{self.series_name} — {self.title}"

    @property
    def is_private(self) -> bool:
        return self.kind == "private"

    @property
    def seats_taken(self) -> int:
        return self.registrations.filter(is_cancelled=False).count()

    @property
    def is_full(self) -> bool:
        return self.capacity is not None and self.seats_taken >= self.capacity

    @property
    def is_closed(self) -> bool:
        return (
            self.registration_closes is not None
            and timezone.localdate() > self.registration_closes
        )

    @property
    def is_open(self) -> bool:
        return self.is_active and not self.is_closed and not self.is_full


class WorkshopRegistration(models.Model):
    PRIVATE_SESSION_CHOICES = [
        ("intake", "Intake session — $75 (45 minutes)"),
        ("private", "Private session — $175 (75 minutes)"),
    ]
    PRIVATE_SESSION_PRICES = {
        "intake": Decimal("75.00"),
        "private": Decimal("175.00"),
    }

    workshop = models.ForeignKey(
        Workshop,
        on_delete=models.PROTECT,
        related_name="registrations",
    )
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    private_session_type = models.CharField(
        max_length=20, choices=PRIVATE_SESSION_CHOICES, blank=True
    )
    message = models.TextField(blank=True)
    is_18_or_older = models.BooleanField(default=False)
    subscribe_newsletter = models.BooleanField(default=False)
    is_paid = models.BooleanField(default=False)
    is_cancelled = models.BooleanField(default=False)
    confirmation_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "workshop registration"
        verbose_name_plural = "workshop registrations"

    def __str__(self) -> str:
        return f"{self.full_name} — {self.workshop.title} ({self.created_at:%Y-%m-%d})"

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    @property
    def amount_due(self) -> Decimal | None:
        if self.workshop.is_private:
            return self.PRIVATE_SESSION_PRICES.get(self.private_session_type)
        return self.workshop.price

    @property
    def offering_label(self) -> str:
        if self.workshop.is_private and self.private_session_type:
            return f"{self.workshop.title} — {self.get_private_session_type_display()}"
        return self.workshop.title

    @property
    def venmo_note(self) -> str:
        return f"{self.full_name} – Intuitive Workshop {self.workshop.title}"

    @property
    def venmo_url(self) -> str:
        params = {"txn": "pay", "note": self.venmo_note}
        if self.amount_due is not None:
            params["amount"] = f"{self.amount_due:.2f}"
        return f"https://venmo.com/{VENMO_USERNAME}?{urlencode(params)}"
