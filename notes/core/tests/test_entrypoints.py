__all__ = ["DjangoEntrypointTests"]

import django.test


class DjangoEntrypointTests(django.test.SimpleTestCase):
    def test_wsgi_application_loads(self):
        from notes.wsgi import application

        self.assertIsNotNone(application)

    def test_asgi_application_loads(self):
        from notes.asgi import application

        self.assertIsNotNone(application)
