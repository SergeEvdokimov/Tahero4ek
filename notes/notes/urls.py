import dj_celery_panel.urls
import dj_control_room_base.urls
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from two_factor.admin import AdminSiteOTPRequired
from two_factor.urls import urlpatterns as two_factor_urlpatterns

import core.auth_utils
import core.views
import download.urls

_two_factor_urls, _two_factor_namespace = two_factor_urlpatterns
_two_factor_urls = [
    path(
        "account/login/",
        core.views.StaffAdminLoginView.as_view(),
        name="login",
    ),
    *(
        url_pattern
        for url_pattern in _two_factor_urls
        if getattr(url_pattern, "name", None) != "login"
    ),
]

urlpatterns = [
    path("", include((_two_factor_urls, _two_factor_namespace))),
    path(
        "admin/welcome/",
        core.views.AdminWelcomeView.as_view(),
        name="admin_welcome",
    ),
    path(
        "admin/ops/",
        core.views.OpsDashboardView.as_view(),
        name="ops_dashboard",
    ),
    path(
        "admin/ops/sergebot/",
        core.views.SergeBotOpsView.as_view(),
        name="ops_sergebot",
    ),
    path(
        "admin/dj-control-room/",
        include(
            (
                core.auth_utils.require_verified_staff_patterns(
                    dj_control_room_base.urls.urlpatterns,
                ),
                "dj_control_room_base",
            ),
        ),
    ),
    path(
        "admin/dj-celery-panel/",
        include(
            (
                core.auth_utils.require_verified_staff_patterns(
                    dj_celery_panel.urls.urlpatterns,
                ),
                "dj_celery_panel",
            ),
        ),
    ),
    path("admin/", admin.site.urls),
    path("api/", include("api.urls")),
    path("api/incident/", include("incident.urls")),
    path("download/", include(download.urls)),
    path("telegram/", include("telegram_bot.urls")),
]

admin.site.__class__ = AdminSiteOTPRequired
admin.site.site_header = "SergeEvdokimov"
admin.site.site_title = "Admin"
admin.site.index_title = "Панель управления"

handler404 = "core.views.portfolio_page_not_found"
handler500 = "core.views.portfolio_server_error"

if settings.DEBUG:
    import debug_toolbar

    urlpatterns += (path("__debug__/", include(debug_toolbar.urls)),)
    urlpatterns += static(
        settings.STATIC_URL,
        document_root=settings.STATIC_ROOT,
    )
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )
