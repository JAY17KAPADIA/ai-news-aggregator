import logging
from dotenv import load_dotenv

load_dotenv()

from app.agent.email_agent import EmailAgent
from app.profiles.user_profile import USER_PROFILE
from app.database.repository import Repository
from app.services.email import send_email, digest_to_html

logger = logging.getLogger(__name__)


def send_digest_email(hours: int = 24, top_n: int = 10):
    try:
        repo = Repository()
        email_agent = EmailAgent(USER_PROFILE)

        digests = repo.get_recent_digests(hours=hours)

        digest = email_agent.generate_email_digest(digests, top_n=top_n)

        html_content = digest_to_html(digest)
        send_email(html_content)

        logger.info("✓ Email sent successfully")
        return {"success": True}

    except Exception as e:
        logger.error(f"✗ Failed to send email: {e}", exc_info=True)
        return {"success": False}


if __name__ == "__main__":
    send_digest_email()
