from django.db import migrations

GROUP_NAME = "Factory Staff"
GRANTS = {
    "rawmaterial": ("view",),
    "finishedgood": ("view",),
    "productionbatch": ("add", "view"),
    "batchmaterial": ("view",),
    "batchoutput": ("view",),
}


def create_factory_staff_group(apps, schema_editor):
    alias = schema_editor.connection.alias
    group_model = apps.get_model("auth", "Group")
    permission_model = apps.get_model("auth", "Permission")
    content_type_model = apps.get_model("contenttypes", "ContentType")

    group, _ = group_model.objects.using(alias).get_or_create(name=GROUP_NAME)
    permissions = []
    for model_name, actions in GRANTS.items():
        model = apps.get_model("factory", model_name)
        content_type, _ = content_type_model.objects.using(alias).get_or_create(
            app_label="factory", model=model_name
        )
        for action in actions:
            permission, _ = permission_model.objects.using(alias).get_or_create(
                content_type=content_type,
                codename=f"{action}_{model_name}",
                defaults={"name": f"Can {action} {model._meta.verbose_name}"},
            )
            permissions.append(permission)

    group.permissions.add(*permissions)


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
        ("factory", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_factory_staff_group, reverse_code=migrations.RunPython.noop),
    ]
