import csv

from django.contrib import admin
from django.http import HttpResponse
from .models import (
    BookingRequest,
    ConsentSubmission,
    Review,
    Service,
    ServiceCategory,
    Workshop,
    WorkshopRegistration,
)


@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "order"]
    list_editable = ["order"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ["title", "category", "price", "is_active", "order"]
    list_editable = ["is_active", "order"]
    list_filter = ["is_active", "category"]
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ["title", "description"]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["author_name", "category", "rating", "service", "is_approved", "is_featured", "order"]
    list_editable = ["is_approved", "is_featured", "order"]
    list_filter = ["is_approved", "is_featured", "rating", "category"]
    search_fields = ["author_name", "body"]


@admin.register(ConsentSubmission)
class ConsentSubmissionAdmin(admin.ModelAdmin):
    list_display = ["client_name", "form_type", "session_date", "date_signed", "created_at"]
    list_filter = ["form_type", "created_at"]
    search_fields = ["client_name", "typed_signature"]
    readonly_fields = ["created_at", "ip_address"]
    date_hierarchy = "created_at"


@admin.register(BookingRequest)
class BookingRequestAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "service_type", "preferred_format", "preferred_datetime", "is_confirmed", "created_at"]
    list_editable = ["is_confirmed"]
    list_filter = ["is_confirmed", "preferred_format", "service_type", "created_at"]
    search_fields = ["name", "email", "message"]
    readonly_fields = ["created_at"]
    date_hierarchy = "created_at"


@admin.register(Workshop)
class WorkshopAdmin(admin.ModelAdmin):
    list_display = ["title", "kind", "start_date", "price", "seats", "registration_closes", "is_active", "order"]
    list_editable = ["is_active", "order"]
    list_filter = ["kind", "is_active"]
    prepopulated_fields = {"slug": ("title",)}
    search_fields = ["title", "series_name"]

    @admin.display(description="Seats")
    def seats(self, obj: Workshop) -> str:
        if obj.capacity is None:
            return str(obj.seats_taken)
        return f"{obj.seats_taken} / {obj.capacity}"


@admin.register(WorkshopRegistration)
class WorkshopRegistrationAdmin(admin.ModelAdmin):
    list_display = ["full_name", "email", "phone", "workshop", "private_session_type", "amount_due", "is_paid", "is_cancelled", "created_at"]
    list_editable = ["is_paid", "is_cancelled"]
    list_filter = ["workshop", "is_paid", "is_cancelled", "subscribe_newsletter"]
    search_fields = ["first_name", "last_name", "email", "phone"]
    readonly_fields = ["confirmation_token", "created_at"]
    date_hierarchy = "created_at"
    actions = ["export_csv"]

    @admin.action(description="Export selected registrations to CSV")
    def export_csv(self, request, queryset) -> HttpResponse:
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="workshop_registrations.csv"'
        writer = csv.writer(response)
        writer.writerow(["First Name", "Last Name", "Email", "Phone", "Offering", "Amount Due", "Paid", "Cancelled", "Mailing List", "Message", "Registered"])
        for r in queryset.select_related("workshop"):
            writer.writerow([
                r.first_name,
                r.last_name,
                r.email,
                r.phone,
                r.offering_label,
                r.amount_due or "",
                "Yes" if r.is_paid else "No",
                "Yes" if r.is_cancelled else "No",
                "Yes" if r.subscribe_newsletter else "No",
                r.message,
                f"{r.created_at:%Y-%m-%d %H:%M}",
            ])
        return response
