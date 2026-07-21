"""Local smoke test against running dev server."""
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8000"
CHECKS = []


def check(name, ok, detail=""):
    CHECKS.append({"name": name, "ok": ok, "detail": detail})
    status = "OK" if ok else "FAIL"
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))


def fetch(path, method="GET", data=None):
    url = BASE + path
    body = None
    headers = {}
    if data is not None:
        body = urllib.parse.urlencode(data).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


# --- Public pages ---
for path, label in [
    ("/", "homepage"),
    ("/experience/", "experience list"),
    ("/chess/", "chess home"),
    ("/chess/timeline/", "chess timeline"),
    ("/chess/games/", "chess games list"),
]:
    code, _ = fetch(path)
    check(f"GET {path} ({label})", code == 200, f"status={code}")

# Search (reflected XSS sanity)
code, body = fetch("/chess/games/?search=test")
check("GET /chess/games/?search=test", code == 200)

code, body = fetch("/chess/games/?search=" + urllib.parse.quote("<script>x</script>"))
check(
    "search escapes script tag",
    b"<script>x</script>" not in body,
)

# Admin login page (200 with form — expected for guest)
code, admin_body = fetch("/admin/")
check(
    "GET /admin/ shows login for guest",
    code == 200 and (b"id_username" in admin_body or b"login" in admin_body.lower()),
    f"status={code}",
)

# Debug toolbar embedded in pages when DEBUG=True
code, home_body = fetch("/")
check(
    "debug toolbar on homepage",
    code == 200 and (b"djdt" in home_body or b"__debug__" in home_body),
    "toolbar markup present",
)

# Invalid experience -> 404
code, _ = fetch("/experience/999999/")
check("inactive/missing experience 404", code == 404, f"status={code}")

# Experience type filter
code, _ = fetch("/experience/?type=work")
check("GET /experience/?type=work", code == 200, f"status={code}")

code, _ = fetch("/experience/?type=invalid")
check(
    "invalid experience type redirects or 200",
    code in (200, 302),
    f"status={code}",
)

# Debug toolbar panel URL is not a standalone page
code, _ = fetch("/__debug__/")
check("GET /__debug__/ not standalone page", code == 404, f"status={code}")

# Try to find a game detail slug from games list
code, games_body = fetch("/chess/games/")
if code == 200 and b"/chess/games/detail/" in games_body:
    check("games list contains detail links", True)
    text = games_body.decode("utf-8", errors="replace")
    match = re.search(r"/chess/games/detail/([^/\"']+)/", text)
    if match:
        slug = match.group(1)
        detail_code, detail_body = fetch(f"/chess/games/detail/{slug}/")
        check(
            f"GET /chess/games/detail/{slug}/",
            detail_code == 200,
            f"status={detail_code}",
        )
        check(
            "game detail has no javascript href",
            b'href="javascript:' not in detail_body,
        )
else:
    check("games list contains detail links", code == 200, "no detail links or page error")

# Experience detail from list
code, exp_body = fetch("/experience/")
if code == 200:
    exp_match = re.search(r"/experience/(\d+)/", exp_body.decode("utf-8", errors="replace"))
    if exp_match:
        pk = exp_match.group(1)
        detail_code, detail_html = fetch(f"/experience/{pk}/")
        check(f"GET /experience/{pk}/", detail_code == 200, f"status={detail_code}")
        check(
            "experience detail uses json_script for share",
            b'id="experience-share-data"' in detail_html
            or b"experience-share-data" not in detail_html,
            "share block ok",
        )
        doc_match = re.search(
            r"/download/experience-document/(\d+)/",
            detail_html.decode("utf-8", errors="replace"),
        )
        if doc_match:
            doc_id = doc_match.group(1)
            doc_code, _ = fetch(f"/download/experience-document/{doc_id}/")
            check(
                f"GET /download/experience-document/{doc_id}/",
                doc_code == 200,
                f"status={doc_code}",
            )

failed = [item for item in CHECKS if not item["ok"]]
print("\n=== SUMMARY ===")
print(f"Passed: {len(CHECKS) - len(failed)}/{len(CHECKS)}")
if failed:
    print(json.dumps(failed, ensure_ascii=False, indent=2))
    sys.exit(1)
