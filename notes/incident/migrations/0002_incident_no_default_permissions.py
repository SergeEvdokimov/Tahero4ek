# Generated manually — drop auth permissions for Incident (superuser-only).

from django.db import migrations


def purge_incident_permissions(apps, schema_editor):
    ContentType = apps.get_model("contenttypes", "ContentType")
    Permission = apps.get_model("auth", "Permission")
    Group = apps.get_model("auth", "Group")
    User = apps.get_model("auth", "User")

    cts = ContentType.objects.filter(app_label="incident", model="incident")
    perms = Permission.objects.filter(content_type__in=cts)
    if not perms.exists():
        return

    perm_ids = list(perms.values_list("pk", flat=True))
    through_group = Group.permissions.through
    through_user = User.user_permissions.through
    through_group.objects.filter(permission_id__in=perm_ids).delete()
    through_user.objects.filter(permission_id__in=perm_ids).delete()
    perms.delete()


def noop_reverse(apps, schema_editor):
    # Permissions are recreated by Django only when default_permissions
    # are non-empty; reverse is intentionally a no-op.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("incident", "0001_initial_incident"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.AlterModelOptions(
            name="incident",
            options={
                "default_permissions": (),
                "ordering": ("-created_at",),
                "permissions": (),
                "verbose_name": "Инцидент",
                "verbose_name_plural": "Инциденты",
            },
        ),
        migrations.RunPython(purge_incident_permissions, noop_reverse),
    ]
