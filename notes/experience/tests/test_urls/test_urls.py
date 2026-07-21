__all__ = []


import django.test
import django.urls

import experience.views


class URLTests(django.test.TestCase):
    def test_experience_list_url(self):
        url = django.urls.reverse("experience:list")
        self.assertEqual(
            django.urls.resolve(url).func,
            experience.views.experience_list,
        )

    def test_experience_detail_url(self):
        url = django.urls.reverse("experience:detail", kwargs={"pk": 1})
        self.assertEqual(
            django.urls.resolve(url).func,
            experience.views.experience_detail,
        )
