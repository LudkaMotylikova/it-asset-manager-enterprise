from django.urls import path    # module for URL routing
from . import views # import views from the current package (inventory)
                    # . means the current package, which is inventory in this case
                    # also possible: from inventory import views (path("", dashboard, name="dashboard"))
app_name = "inventory"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("employees/", views.employees, name="employees"),
    path("assets/", views.assets, name="assets"),
    path("employees/add/", views.employee_create, name="employee_create"),
    path("employees/<int:pk>/edit/", views.employee_update, name="employee_update"),
    path("employees/<int:pk>/delete/", views.employee_delete, name="employee_delete"),
    path("assets/add/", views.asset_create, name="asset_create"),
    path("assets/<int:pk>/edit/", views.asset_update, name="asset_update"),
    path("assets/<int:pk>/delete/", views.asset_delete, name="asset_delete"),
    path("assets/<int:pk>/release/", views.asset_release, name="asset_release"),
    path("assets/<int:pk>/assign/", views.asset_assign, name="asset_assign"),
    path("assets/<int:pk>/retire/", views.asset_retire, name="asset_retire"),
    path("assets/<int:pk>/", views.asset_detail, name="asset_detail"),
    path("assets/export/", views.asset_export, name="asset_export"),
    path("assets/import/", views.asset_import, name="asset_import"),
    path("employees/<int:pk>/", views.employee_detail, name="employee_detail"),
    ]