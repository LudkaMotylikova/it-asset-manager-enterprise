from django.contrib import admin  # module for the admin site
from django.contrib.auth import views as auth_views # alias for authentication views (login, logout)
from django.urls import path, include # module for URL routing and including other URL configurations

urlpatterns = [                         # list of URL patterns for the project
    path("admin/", admin.site.urls),
    path("login/", auth_views.LoginView.as_view( # LoginView + LogoutView are Django classes
        template_name="inventory/login.html"
    ), name="login"),

    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", include("inventory.urls")),    # inventory.urls -> inventory/urls.py
]
