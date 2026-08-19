import django.urls

import download.views

app_name = "download"

urlpatterns = [
    django.urls.path(
        "experience-document/<int:document_id>/",
        download.views.download_experience_document,
        name="download_experience_document",
    ),
    django.urls.path(
        "experience-document/<int:document_id>/view/",
        download.views.download_experience_document,
        kwargs={"inline": True},
        name="view_experience_document",
    ),
]
