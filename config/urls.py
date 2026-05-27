from django.conf.urls.i18n import i18n_patterns
from django.contrib import admin
from django.urls import include, path

from apps.shortener import urls as shortener_urls

urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
]

urlpatterns += i18n_patterns(
    *shortener_urls.i18n_urlpatterns,
    prefix_default_language=False,
)

# Non-localized short-link redirect — MUST stay last (catches every short_code).
urlpatterns += shortener_urls.urlpatterns
