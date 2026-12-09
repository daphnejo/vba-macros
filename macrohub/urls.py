"""Root URL configuration for MacroHub."""
from django.conf import settings
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path, re_path

from .views import serve_public_media

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),  # provides the `set_language` view
    path("auth/", include("account.urls")),
    path("", lambda request: redirect("register_email")),
    path("macros/", include("macros.urls")),
]

if settings.DEBUG:
    # Development-only media serving (static files are served by runserver itself).
    # Private uploads (assignment solutions) are refused here and are only
    # available through the permission-checked `submission_file` view.
    urlpatterns += [
        re_path(rf"^{settings.MEDIA_URL.lstrip('/')}(?P<path>.*)$", serve_public_media),
    ]
