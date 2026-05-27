from django.urls import path

from apps.shortener import views

# Localized routes (mounted under i18n_patterns).
i18n_urlpatterns = [
    path("", views.home, name="home"),
    path("dashboard/<str:short_code>/", views.dashboard, name="dashboard"),
    path("htmx/clicks/<str:short_code>/", views.click_table, name="click_table"),
]

# Non-localized catch-all — short links must stay bare, with no language prefix.
urlpatterns = [
    path("<str:short_code>/", views.redirect_link, name="redirect_link"),
]
