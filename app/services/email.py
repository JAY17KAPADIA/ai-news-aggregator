import html
import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

logger = logging.getLogger(__name__)


# =================================================
# SAFE getter (supports dict + object)
# =================================================
def _get(obj, key, default=""):
    if isinstance(obj, dict):
        return str(obj.get(key, default) or default)
    return str(getattr(obj, key, default) or default)


# =================================================
# Convert digest to HTML
# =================================================
def digest_to_html(digest):
    """
    Accepts digest as dict OR object
    Returns HTML string
    """

    articles = (
        digest.get("articles")
        if isinstance(digest, dict)
        else getattr(digest, "articles", [])
    )

    title = (
        digest.get("title")
        if isinstance(digest, dict)
        else getattr(digest, "title", "AI News Digest")
    )

    html_parts = [
        "<html><body>",
        f"<h2>{html.escape(title)}</h2>",
    ]

    if not articles:
        html_parts.append("<p>No articles available.</p>")
    else:
        for article in articles:
            article_title = _get(article, "title", "Untitled")
            url = _get(article, "url", "#")
            source = _get(article, "source", "Unknown")
            summary = _get(article, "summary", "")
            published_at = _get(article, "published_at", "")

            html_parts.append("<hr>")
            html_parts.append(
                f"<h3><a href='{html.escape(url)}'>{html.escape(article_title)}</a></h3>"
            )

            meta = " | ".join(x for x in [source, published_at] if x)
            if meta:
                html_parts.append(f"<small>{html.escape(meta)}</small>")

            if summary:
                html_parts.append(f"<p>{html.escape(summary)}</p>")

    html_parts.append("</body></html>")
    return "\n".join(html_parts)


# =================================================
# Send email
# =================================================
def send_email(html_content: str):
    """
    Sends email using Gmail SMTP
    Fully compatible with process_email.py
    """

    subject = "📰 Daily AI News Digest"

    # ---- ENV (supports your current .env) ----
    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))

    smtp_user = os.getenv("SMTP_USER") or os.getenv("MY_EMAIL")
    smtp_password = os.getenv("SMTP_PASSWORD") or os.getenv("APP_PASSWORD")

    from_email = os.getenv("FROM_EMAIL") or smtp_user
    to_email = os.getenv("TO_EMAIL") or smtp_user

    # ---- Validation ----
    missing = []
    if not smtp_user:
        missing.append("SMTP_USER / MY_EMAIL")
    if not smtp_password:
        missing.append("SMTP_PASSWORD / APP_PASSWORD")

    if missing:
        raise RuntimeError(
            f"Missing required email configuration: {', '.join(missing)}"
        )

    # ---- Build email ----
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_email
    msg["To"] = to_email

    msg.attach(MIMEText(html_content, "html"))

    # ---- Send ----
    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(smtp_user, smtp_password)
            server.sendmail(from_email, to_email, msg.as_string())

        logger.info("✓ Email sent successfully")

    except smtplib.SMTPAuthenticationError as e:
        logger.error("✗ Gmail authentication failed (check App Password)")
        raise e

    except Exception as e:
        logger.error(f"✗ Failed to send email: {e}")
        raise
