__all__ = ["Command"]

import json

from django.core.management.base import BaseCommand, CommandError
from django.test import Client

from incident.services import RATE_LIMIT


class Command(BaseCommand):
    """
    Local/prod-ready API smoke without browser.

    Covers: CSRF seed, create, status, honeypot.
    Run: python manage.py smoke_incident_api
    """

    help = "Smoke-test /api/incident/ create+status flows."  # noqa: A003

    def handle(self, *args, **options):
        client = Client(enforce_csrf_checks=True)
        seed = client.get("/api/incident/")
        if seed.status_code != 200:
            raise CommandError(f"GET create failed: {seed.status_code}")

        if "csrftoken" not in client.cookies:
            raise CommandError("CSRF cookie missing after GET /api/incident/")

        csrf = client.cookies["csrftoken"].value
        payload = {
            "category": "bug",
            "title": "Smoke incident title",
            "description": (
                "Automated smoke repro with enough characters for validation."
            ),
            "login": "smoke_bot",
            "contact": "@smoke_tg",
        }
        created = client.post(
            "/api/incident/",
            data=json.dumps(payload),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
            REMOTE_ADDR="198.51.100.20",
        )
        if created.status_code != 201:
            raise CommandError(f"POST create failed: {created.status_code}")

        body = created.json()
        token = body.get("token") or ""
        if len(token) < 32:
            raise CommandError("Create response missing token")

        status = client.get(f"/api/incident/t/{token}/")
        if status.status_code != 200:
            raise CommandError(f"Status failed: {status.status_code}")

        if "description" in status.json():
            raise CommandError("Status leaked description")

        honey = client.post(
            "/api/incident/",
            data=json.dumps(
                {
                    **payload,
                    "title": "Honey smoke",
                    "website": "http://bots.example",
                },
            ),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
            REMOTE_ADDR="198.51.100.21",
        )
        if honey.status_code != 201:
            raise CommandError(f"Honeypot failed: {honey.status_code}")

        fake = honey.json().get("token") or ""
        fake_status = client.get(f"/api/incident/t/{fake}/")
        if fake_status.status_code != 404:
            raise CommandError("Honeypot token should 404 on status")

        self.stdout.write(
            self.style.SUCCESS(
                "smoke_incident_api OK " f"(rate_limit={RATE_LIMIT}/h)",
            ),
        )
