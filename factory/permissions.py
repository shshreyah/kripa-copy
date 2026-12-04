"""Access checks shared by IMS views, templates, and stock services."""


def can_manage_ims(user):
    return user.is_authenticated and user.is_active and user.is_superuser


def can_view_dashboard(user):
    return can_manage_ims(user) or (
        user.is_authenticated
        and user.is_active
        and user.has_perms(("factory.view_rawmaterial", "factory.view_finishedgood"))
    )


def can_log_production(user):
    return user.is_authenticated and user.is_active and user.has_perms(
        ("factory.add_productionbatch", "factory.view_productionbatch")
    )
