import os
from celery import shared_task
from dotenv import load_dotenv
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from logging_config import get_logger

load_dotenv()
logger = get_logger(__name__)

EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.example.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", 587))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "user@example.com")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "password")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "True") == "True"
EMAIL_FROM = os.environ.get("EMAIL_FROM", EMAIL_HOST_USER)

@shared_task(bind=True, max_retries=3, default_retry_delay=60, queue=os.environ.get("EMAIL_QUEUE", "email-queue"))
def send_welcome_email(self, employee_email, customer_email, customer_name):
    subject = "Welcome to FurnitureApp!"
    body = f"""
    Hi {customer_name},\n\nWelcome to FurnitureApp!\n\nBest regards,\n{employee_email}
    """
    msg = MIMEMultipart()
    msg['From'] = EMAIL_FROM
    msg['To'] = customer_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))
    try:
        with smtplib.SMTP(EMAIL_HOST, EMAIL_PORT) as server:
            if EMAIL_USE_TLS:
                server.starttls()
            server.login(EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)
            server.sendmail(EMAIL_FROM, customer_email, msg.as_string())
        logger.info(
            "send_welcome_email_succeeded",
            customer_email=customer_email,
            customer_name=customer_name,
        )
    except Exception as exc:
        logger.warning(
            "send_welcome_email_failed_will_retry",
            customer_email=customer_email,
            error=str(exc),
            retry_count=getattr(self.request, "retries", 0),
        )
        raise self.retry(exc=exc) from exc
