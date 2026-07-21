__all__ = ["get_request_client_ip", "staff_may_manage_documents"]


def get_request_client_ip(request):
    if request is None:
        return "unknown"

    client_ip = request.META.get("REMOTE_ADDR", "unknown")
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        client_ip = forwarded_for.split(",")[0].strip()
    return client_ip


def staff_may_manage_documents(user):
    return (
        user.is_authenticated
        and user.is_staff
        and user.is_verified()
    )
