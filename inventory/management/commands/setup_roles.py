from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.db import transaction


class Command(BaseCommand):

    help = "Creates application roles and assigns permissions."

    @transaction.atomic
    def handle(self, *args, **options):

        roles = {
            "Administrator": [
                "view_asset",
                "add_asset",
                "change_asset",
                "delete_asset",
                "view_employee",
                "add_employee",
                "change_employee",
                "delete_employee",
            ],
            "IT Manager": [
                "view_asset",
                "add_asset",
                "change_asset",
                "view_employee",
                "add_employee",
                "change_employee",
            ],
            "Viewer": [
                "view_asset",
                "view_employee",
            ],
        }

        for role_name, codenames in roles.items():

            group, created = Group.objects.get_or_create(
                name=role_name
            )

            permissions = Permission.objects.filter(
                content_type__app_label="inventory",
                codename__in=codenames
            )

            group.permissions.set(permissions)

            self.stdout.write(
                self.style.SUCCESS(
                    f"Role configured: {role_name}"
                )
            )