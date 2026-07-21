import django.urls

import experience.views

app_name = "experience"

urlpatterns = [
    django.urls.path("", experience.views.experience_list, name="list"),
    django.urls.path(
        "<int:pk>/",
        experience.views.experience_detail,
        name="detail",
    ),
]
