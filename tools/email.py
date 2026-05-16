import os
import resend


def send_email(to: str, subject: str, body: str) -> str:
    """
    Send an email using Resend.

    Args:
        to:      Recipient email address
        subject: Email subject line
        body:    Plain text or HTML email body

    Returns:
        Success message with email ID, or error message
    """
    resend.api_key = os.getenv("RESEND_API_KEY")
    from_email = os.getenv("AGENCY_FROM_EMAIL", "onboarding@resend.dev")

    # Free tier restriction — can only send to verified email
    # In production this restriction is removed with a verified domain
    forced_to = os.getenv("AGENCY_TO_EMAIL")
    if forced_to:
        actual_to = forced_to
    else:
        actual_to = to

    try:
        response = resend.Emails.send({
            "from": from_email,
            "to": actual_to,
            "subject": subject,
            "html": body if "<" in body else body.replace("\n", "<br>"),
        })

        email_id = response.get("id", "unknown")

        return (
            f"Email sent successfully.\n"
            f"Email ID: {email_id}\n"
            f"To: {actual_to}\n"
            f"Subject: {subject}"
        )

    except Exception as e:
        return f"Email failed: {str(e)}"