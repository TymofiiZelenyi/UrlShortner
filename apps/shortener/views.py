from django.db.models import Count
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404, redirect, render

from apps.shortener.forms import LinkForm
from apps.shortener.models import Link
from apps.shortener.services import get_client_ip, record_click


def home(request):
    """Render the home page with the URL shortening form.

    GET:  display empty form.
    POST: validate, create Link, return HTMX partial or redirect to dashboard.
    """
    if request.method == "POST":
        form = LinkForm(request.POST)
        if form.is_valid():
            link = form.save(commit=False)
            link.short_code = Link.generate_short_code()
            link.created_by_ip = get_client_ip(request)
            link.save()

            if request.headers.get("HX-Request"):
                return render(request, "partials/link_created.html", {"link": link})
            return redirect("dashboard", short_code=link.short_code)
    else:
        form = LinkForm()

    return render(request, "home.html", {"form": form})


def redirect_link(request, short_code: str):
    """Look up the Link by short_code, record the click, and redirect.

    Click recording (including non-blocking GeoIP lookup) is delegated
    to services.record_click so the redirect is never delayed.
    """
    link = get_object_or_404(Link, short_code=short_code)
    record_click(link, request)
    return redirect(link.original_url)


def dashboard(request, short_code: str):
    """Show analytics dashboard for a shortened link.

    Queries clicks grouped by day, country (top 10), and device type.
    """
    link = get_object_or_404(Link, short_code=short_code)

    clicks_by_day = (
        link.clicks.annotate(date=TruncDate("clicked_at"))
        .values("date")
        .annotate(count=Count("id"))
        .order_by("date")
    )

    clicks_by_country = (
        link.clicks.values("country")
        .annotate(count=Count("id"))
        .order_by("-count")[:10]
    )

    clicks_by_device = (
        link.clicks.values("device_type")
        .annotate(count=Count("id"))
        .order_by("-count")
    )

    context = {
        "link": link,
        "clicks_by_day": list(clicks_by_day),
        "clicks_by_country": list(clicks_by_country),
        "clicks_by_device": list(clicks_by_device),
        "recent_clicks": link.clicks.all()[:20],
    }
    return render(request, "dashboard.html", context)


def click_table(request, short_code: str):
    """Return the last 20 clicks partial for HTMX auto-refresh.

    This endpoint is intended to be polled by HTMX.
    """
    link = get_object_or_404(Link, short_code=short_code)
    clicks = link.clicks.all()[:20]
    return render(request, "partials/click_table.html", {"link": link, "clicks": clicks})
