__all__ = ["RootUrlsDebugTests"]

import importlib
import sys

from django.conf import settings
import django.test
from django.test import override_settings


@override_settings(DEBUG=True)
class RootUrlsDebugTests(django.test.SimpleTestCase):
    """
    Django's test runner forces settings.DEBUG=False before the first request,
    so notes.urls is often imported without the debug_toolbar/static branches.
    Reload under DEBUG=True to exercise those lines meaningfully.
    """

    def test_debug_urlpatterns_include_toolbar_static_and_media(self):
        self.assertTrue(settings.DEBUG)
        module_name = "notes.urls"
        previous = sys.modules.get(module_name)
        try:
            if module_name in sys.modules:
                urls = importlib.reload(sys.modules[module_name])
            else:
                urls = importlib.import_module(module_name)

            pattern_text = " ".join(str(p.pattern) for p in urls.urlpatterns)
            self.assertIn("__debug__/", pattern_text)
            self.assertIn("static/", pattern_text)
            self.assertIn("media/", pattern_text)
        finally:
            if previous is not None:
                sys.modules[module_name] = previous
                importlib.reload(previous)
