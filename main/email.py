import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger(__name__)


def send_form_email(
    subject: str,
    template_name: str,
    context: dict,
    reply_to: str | None = None,
) -> None:
    """Send a styled HTML form submission email to the site owner."""
    html_body = render_to_string(template_name, context)
    text_body = strip_tags(html_body)

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[settings.CONTACT_EMAIL],
        reply_to=[reply_to] if reply_to else None,
    )
    email.attach_alternative(html_body, "text/html")
    email.send(fail_silently=False)


def send_customer_email(
    subject: str,
    template_name: str,
    context: dict,
    to: str,
) -> None:
    """Send a styled HTML confirmation email to a site visitor."""
    html_body = render_to_string(template_name, context)
    text_body = strip_tags(html_body)

    email = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to],
        reply_to=[settings.CONTACT_EMAIL],
    )
    email.attach_alternative(html_body, "text/html")
    email.send(fail_silently=False)


def send_newsletter(subject: str, body: str, subscribers) -> tuple[int, int, list[str]]:
    """
    Send a newsletter to a queryset/list of Subscriber instances.
    Wraps the plain-text body in a branded HTML template.
    Returns (sent_count, failed_count, error_messages).
    """
    site_url = getattr(settings, "SITE_URL", "").rstrip("/")
    sent = failed = 0
    errors: list[str] = []

    for subscriber in subscribers:
        unsubscribe_url = f"{site_url}/unsubscribe/{subscriber.unsubscribe_token}/"
        context = {
            "body": body,
            "site_url": site_url,
            "unsubscribe_url": unsubscribe_url,
            "subscriber": subscriber,
        }
        html_body = render_to_string("main/emails/newsletter.html", context)
        text_body = (
            f"{body}\n\n---\n"
            f"You are receiving this because you subscribed at {site_url}.\n"
            f"To unsubscribe: {unsubscribe_url}"
        )
        try:
            msg = EmailMultiAlternatives(
                subject=subject,
                body=text_body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[subscriber.email],
            )
            msg.attach_alternative(html_body, "text/html")
            msg.send(fail_silently=False)
            sent += 1
        except Exception as e:
            failed += 1
            errors.append(f"{subscriber.email}: {e}")
            logger.error("Newsletter send failed for %s: %s", subscriber.email, e)

    return sent, failed, errors