__all__ = [
    "IncidentAdmin",
    "IncidentAdminForm",
    "IncidentLogAdmin",
    "IncidentLogInline",
    "QuarantineListFilter",
    "ReporterIpFilter",
]

from django import forms
from django.contrib import admin, messages
from django.utils.html import format_html

from incident.models import Incident, IncidentLog, record_incident_log
from incident.spam import is_auto_quarantined, QUARANTINE_NOTE_PREFIX


class QuarantineListFilter(admin.SimpleListFilter):
    title = "карантин"
    parameter_name = "quarantine"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Auto-quarantine"),
            ("no", "Без карантина"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(
                staff_notes__contains=QUARANTINE_NOTE_PREFIX,
            )

        if self.value() == "no":
            return queryset.exclude(
                staff_notes__contains=QUARANTINE_NOTE_PREFIX,
            )

        return queryset


class ReporterIpFilter(admin.SimpleListFilter):
    title = "IP"
    parameter_name = "ip"

    def lookups(self, request, model_admin):
        qs = Incident.objects.exclude(reporter_ip__isnull=True)
        qs = qs.exclude(reporter_ip="")
        qs = qs.order_by("-created_at")
        ips = qs.values_list("reporter_ip", flat=True).distinct()[:40]
        return [(str(ip), str(ip)) for ip in ips if ip]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(reporter_ip=self.value())

        return queryset


_TRACKED_FIELDS = (
    "category",
    "title",
    "description",
    "reporter_login",
    "reporter_contact",
)


class IncidentAdminForm(forms.ModelForm):
    admin_reply = forms.CharField(
        label="Ответ репортеру",
        required=False,
        widget=forms.Textarea(attrs={"rows": 4}),
        help_text=(
            "Попадёт в лог и на секретную страницу статуса. "
            "Пустое поле ничего не пишет."
        ),
    )

    class Meta:
        model = Incident
        fields = (
            "status",
            "category",
            "title",
            "description",
            "reporter_login",
            "reporter_contact",
            "staff_notes",
        )


class IncidentLogInline(admin.TabularInline):
    model = IncidentLog
    extra = 0
    can_delete = False
    ordering = ("-created_at",)
    fields = (
        "created_at",
        "actor",
        "action",
        "from_status",
        "to_status",
        "message",
    )
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


def _strip_quarantine_notes(notes: str) -> str:
    lines = []
    for line in (notes or "").splitlines():
        if QUARANTINE_NOTE_PREFIX in line and not lines:
            continue

        lines.append(line)

    return "\n".join(lines).strip()


@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    """Incident tickets are superuser-only (sensitive disclosure content)."""

    form = IncidentAdminForm
    inlines = (IncidentLogInline,)
    list_display_links = ("id", "title")
    list_editable = ("status",)
    list_display = (
        "id",
        "title",
        "category",
        "status",
        "quarantine_badge",
        "reporter_login",
        "reporter_ip",
        "created_at",
    )
    list_filter = (
        QuarantineListFilter,
        ReporterIpFilter,
        "status",
        "category",
        "created_at",
    )
    search_fields = (
        "title",
        "public_token",
        "reporter_login",
        "reporter_contact",
        "reporter_ip",
        "description",
        "staff_notes",
    )
    actions = (
        "action_mark_acknowledged",
        "action_mark_rejected",
        "action_mark_closed",
        "action_release_quarantine",
    )
    readonly_fields = (
        "public_token",
        "reporter_ip",
        "user_agent",
        "created_at",
        "updated_at",
    )
    fields = (
        "status",
        "admin_reply",
        "category",
        "title",
        "description",
        "reporter_login",
        "reporter_contact",
        "staff_notes",
        "public_token",
        "reporter_ip",
        "user_agent",
        "created_at",
        "updated_at",
    )

    def save_model(self, request, obj, form, change):
        previous = None
        if change and obj.pk:
            previous = Incident.objects.filter(pk=obj.pk).first()

        super().save_model(request, obj, form, change)
        if previous is None:
            return

        if previous.status != obj.status:
            record_incident_log(
                obj,
                actor=request.user,
                action=IncidentLog.Action.STATUS,
                from_status=previous.status,
                to_status=obj.status,
            )

        reply = (form.cleaned_data.get("admin_reply") or "").strip()
        if reply:
            record_incident_log(
                obj,
                actor=request.user,
                action=IncidentLog.Action.REPLY,
                message=reply,
            )

        if previous.staff_notes != obj.staff_notes:
            record_incident_log(
                obj,
                actor=request.user,
                action=IncidentLog.Action.NOTE,
                message=obj.staff_notes,
            )

        changed = [
            name
            for name in _TRACKED_FIELDS
            if getattr(previous, name) != getattr(obj, name)
        ]
        if changed:
            record_incident_log(
                obj,
                actor=request.user,
                action=IncidentLog.Action.FIELDS,
                message=", ".join(changed),
            )

    @admin.display(description="Карантин", boolean=False)
    def quarantine_badge(self, obj):
        if is_auto_quarantined(obj):
            return format_html(
                '<span style="color:#b42318;font-weight:700">'
                "quarantine</span>",
            )

        return "—"

    @admin.action(description="Закрыть выбранные")
    def _set_status(self, request, queryset, status):
        updated = 0
        for incident in queryset:
            if incident.status == status:
                continue

            previous = incident.status
            incident.status = status
            incident.save(update_fields=["status", "updated_at"])
            record_incident_log(
                incident,
                actor=request.user,
                action=IncidentLog.Action.STATUS,
                from_status=previous,
                to_status=status,
            )
            updated += 1

        return updated

    @admin.action(description="Статус: принята")
    def action_mark_acknowledged(self, request, queryset):
        updated = self._set_status(
            request,
            queryset,
            Incident.Status.ACKNOWLEDGED,
        )
        self.message_user(
            request,
            f"Принято: {updated}.",
            messages.SUCCESS,
        )

    @admin.action(description="Статус: отклонена")
    def action_mark_rejected(self, request, queryset):
        updated = self._set_status(
            request,
            queryset,
            Incident.Status.REJECTED,
        )
        self.message_user(
            request,
            f"Отклонено: {updated}.",
            messages.SUCCESS,
        )

    @admin.action(description="Статус: закрыта")
    def action_mark_closed(self, request, queryset):
        updated = self._set_status(
            request,
            queryset,
            Incident.Status.CLOSED,
        )
        self.message_user(
            request,
            f"Закрыто: {updated}.",
            messages.SUCCESS,
        )

    @admin.action(description="Снять карантин")
    def action_release_quarantine(self, request, queryset):
        released = 0
        for incident in queryset:
            if not is_auto_quarantined(incident):
                continue

            incident.staff_notes = _strip_quarantine_notes(
                incident.staff_notes,
            )
            incident.save(update_fields=["staff_notes", "updated_at"])
            record_incident_log(
                incident,
                actor=request.user,
                action=IncidentLog.Action.QUARANTINE,
                message="снят карантин",
            )
            released += 1

        if released:
            self.message_user(
                request,
                f"Снят карантин: {released}.",
                messages.SUCCESS,
            )
        else:
            self.message_user(
                request,
                "В выборе не было заявок с auto-quarantine.",
                messages.WARNING,
            )

    def _is_superuser(self, request) -> bool:
        return bool(request.user.is_active and request.user.is_superuser)

    def has_module_permission(self, request):
        return self._is_superuser(request)

    def has_view_permission(self, request, obj=None):
        return self._is_superuser(request)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return self._is_superuser(request)

    def has_delete_permission(self, request, obj=None):
        return self._is_superuser(request)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if self._is_superuser(request):
            return qs

        return qs.none()


@admin.register(IncidentLog)
class IncidentLogAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "incident",
        "action",
        "from_status",
        "to_status",
        "actor",
        "created_at",
    )
    list_filter = ("action", "created_at")
    search_fields = ("message", "incident__title", "incident__public_token")
    readonly_fields = (
        "incident",
        "actor",
        "action",
        "from_status",
        "to_status",
        "message",
        "created_at",
    )

    def has_module_permission(self, request):
        return bool(request.user.is_active and request.user.is_superuser)

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
