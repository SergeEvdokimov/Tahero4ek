__all__ = ["otp_login_client", "MINIMAL_PDF_BYTES", "MINIMAL_PNG_BYTES"]

from django_otp import DEVICE_ID_SESSION_KEY
from django_otp.plugins.otp_totp.models import TOTPDevice

MINIMAL_PDF_BYTES = b"%PDF-1.4\n% minimal test document\n"
MINIMAL_PNG_BYTES = b"\x89PNG\r\n\x1a\n" + (b"\x00" * 16)


def otp_login_client(client, user, *, device_name="default"):
    """Mark the test client as OTP-verified for staff admin access."""
    device, _ = TOTPDevice.objects.get_or_create(
        user=user,
        name=device_name,
        defaults={"confirmed": True},
    )
    if not device.confirmed:
        device.confirmed = True
        device.save(update_fields=["confirmed"])

    client.force_login(
        user,
        backend="django.contrib.auth.backends.ModelBackend",
    )
    session = client.session
    session[DEVICE_ID_SESSION_KEY] = device.persistent_id
    session.save()
    return device
