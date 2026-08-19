__all__ = ["csp"]


def csp(request):
    return {"csp_nonce": getattr(request, "csp_nonce", "")}
