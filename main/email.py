from django.conf import settings
from django.core.mail import EmailMessage
from django.template.loader import render_to_string


def send_form_email(
    subject: str,
    template_name: str,
    context: dict,
    reply_to: str | None = None,
) -> None:
    """Send a form submission email to the site owner."""
    body = render_to_string(template_name, context)
    email = EmailMessage(
        subject=subject,
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[settings.CONTACT_EMAIL],
        reply_to=[reply_to] if reply_to else None,
    )
    email.send(fail_silently=False)


def send_newsletter(subject: str, body: str, subscribers) -> tuple[int, int]:
    """
    Send a newsletter to a queryset/list of Subscriber instances.
    Appends a personalised unsubscribe link to every message.
    Returns (sent_count, failed_count).
    """
    site_url = getattr(settings, "SITE_URL", "").rstrip("/")
    sent = failed = 0

    for subscriber in subscribers:
        unsubscribe_url = f"{site_url}/unsubscribe/{subscriber.unsubscribe_token}/"
        full_body = (
            f"{body}\n\n"
            f"---\n"
            f"You are receiving this because you subscribed at {site_url}.\n"
            f"To unsubscribe: {unsubscribe_url}"
        )
        try:
            EmailMessage(
                subject=subject,
                body=full_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[subscriber.email],
            ).send(fail_silently=False)
            sent += 1
        except Exception:
            failed += 1

    return sent, failed