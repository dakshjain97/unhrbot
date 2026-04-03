from __future__ import annotations

import random
import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from app.config import settings
from app.clients import resolve_client_id, get_client_name

# In-memory OTP store: {email: {otp, expires_at}}
# Resets on server restart — sufficient for session-only auth
_otp_store: dict[str, dict] = {}


def _generate_otp() -> str:
    return str(random.randint(100000, 999999))


def _send_email(to_email: str, otp: str, client_name: str) -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Your {client_name} HR Assistant OTP"
    msg["From"] = settings.smtp_from
    msg["To"] = to_email

    body = f"""
Hi,

Your one-time password (OTP) for the {client_name} HR Assistant is:

    {otp}

This OTP is valid for {settings.otp_expiry_seconds // 60} minutes.
Do not share it with anyone.

— HR Assistant
"""
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
        server.ehlo()
        server.starttls()
        server.login(settings.smtp_user, settings.smtp_password)
        server.sendmail(settings.smtp_from, to_email, msg.as_string())


def send_otp(email: str) -> dict:
    """
    Validate the email domain, generate an OTP, send it, and store it.

    Returns:
        {success: bool, client_id: str, client_name: str, error: str}
    """
    email = email.strip().lower()
    client_id = resolve_client_id(email)

    if not client_id:
        return {"success": False, "error": "Email domain not recognised. Please use your company email."}

    client_name = get_client_name(client_id)
    otp = _generate_otp()

    _otp_store[email] = {
        "otp": otp,
        "client_id": client_id,
        "expires_at": time.time() + settings.otp_expiry_seconds,
    }

    try:
        _send_email(email, otp, client_name)
    except Exception as e:
        return {"success": False, "error": f"Failed to send OTP email: {e}"}

    return {"success": True, "client_id": client_id, "client_name": client_name}


def verify_otp(email: str, otp_input: str) -> dict:
    """
    Verify a submitted OTP against the store.

    Returns:
        {success: bool, client_id: str, client_name: str, error: str}
    """
    email = email.strip().lower()
    record = _otp_store.get(email)

    if not record:
        return {"success": False, "error": "No OTP found for this email. Please request a new one."}

    if time.time() > record["expires_at"]:
        _otp_store.pop(email, None)
        return {"success": False, "error": "OTP has expired. Please request a new one."}

    if otp_input.strip() != record["otp"]:
        return {"success": False, "error": "Incorrect OTP. Please try again."}

    # Valid — clear it so it can't be reused
    _otp_store.pop(email)
    client_id = record["client_id"]

    return {
        "success": True,
        "client_id": client_id,
        "client_name": get_client_name(client_id),
    }
