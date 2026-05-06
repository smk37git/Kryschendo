from django.contrib import admin, messages
from django.shortcuts import render, redirect
from django.urls import path

from .email import send_newsletter
from .forms import NewsletterForm
from .models import ContactSubmission, Subscriber


@admin.register(ContactSubmission)
class ContactSubmissionAdmin(admin.ModelAdmin):
    list_display = ["name", "email", "created_at", "is_read"]
    list_filter = ["is_read", "created_at"]
    list_editable = ["is_read"]
    search_fields = ["name", "email", "message"]
    readonly_fields = ["created_at"]


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ["email", "name", "is_active", "subscribed_at"]
    list_editable = ["is_active"]
    list_filter = ["is_active", "subscribed_at"]
    search_fields = ["email", "name"]
    readonly_fields = ["subscribed_at", "unsubscribe_token"]
    date_hierarchy = "subscribed_at"

    # ------------------------------------------------------------------ #
    # Extra URL: /admin/main/subscriber/send-newsletter/                  #
    # ------------------------------------------------------------------ #

    def get_urls(self):
        custom = [
            path(
                "send-newsletter/",
                self.admin_site.admin_view(self.send_newsletter_view),
                name="main_subscriber_send_newsletter",
            ),
        ]
        return custom + super().get_urls()

    def send_newsletter_view(self, request):
        """Compose-and-send view for the admin."""
        if request.method == "POST":
            form = NewsletterForm(request.POST)
            if form.is_valid():
                subject = form.cleaned_data["subject"]
                body = form.cleaned_data["body"]
                send_to = form.cleaned_data["send_to"]

                queryset = (
                    Subscriber.objects.filter(is_active=True)
                    if send_to == "active"
                    else Subscriber.objects.all()
                )

                sent, failed = send_newsletter(subject, body, queryset)

                level = messages.SUCCESS if not failed else messages.WARNING
                self.message_user(
                    request,
                    f"Newsletter sent: {sent} delivered, {failed} failed.",
                    level=level,
                )
                return redirect("..")  # back to subscriber changelist
        else:
            form = NewsletterForm()

        # Reuse Django's built-in admin change-form template layout
        context = {
            **self.admin_site.each_context(request),
            "title": "Send Newsletter",
            "form": form,
            "opts": self.model._meta,  # breadcrumb / app-label context
            "active_count": Subscriber.objects.filter(is_active=True).count(),
            "total_count": Subscriber.objects.count(),
        }
        return render(request, "admin/main/subscriber/send_newsletter.html", context)

    # ------------------------------------------------------------------ #
    # "Send Newsletter" button in the changelist header                   #
    # ------------------------------------------------------------------ #

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["send_newsletter_url"] = "send-newsletter/"
        return super().changelist_view(request, extra_context=extra_context)