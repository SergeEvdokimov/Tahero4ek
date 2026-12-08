from django.urls import path

from incident.views import IncidentCreateView, IncidentStatusView

app_name = "incident"

urlpatterns = [
    path("", IncidentCreateView.as_view(), name="create"),
    path(
        "t/<str:token>/",
        IncidentStatusView.as_view(),
        name="status",
    ),
]
