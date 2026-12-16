from django.contrib import admin
from .models import Employee, Asset

# I want to maintain 2 models
# admin.site.register(Employee)
# admin.site.register(Asset)

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "email", "department")
    search_fields = ("first_name", "last_name", "email")
    list_filter = ("department",)
    ordering = ("last_name", "first_name")


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "asset_tag",
        "serial_number",
        "manufacturer",
        "model_name",
        "category",
        "location",
        "purchase_price",
        "assigned_to",
        "status"
    )

    search_fields = (
        "name",
        "asset_tag",
        "serial_number",
        "manufacturer",
        "model_name",
        "category",
        "location"
    )

    list_filter = (
        "category",
        "purchase_date",
        "manufacturer",
        "location",
        "status"
    )

    readonly_fields = ("created_at", "updated_at", "status", "assigned_to")

    ordering = ("-purchase_price", "name")