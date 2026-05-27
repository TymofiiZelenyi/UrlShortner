from unittest.mock import MagicMock, patch

from django.test import TestCase
from django.urls import reverse

from apps.shortener.models import Click, Link


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_link(short_code: str = "abc123", url: str = "https://example.com") -> Link:
    return Link.objects.create(original_url=url, short_code=short_code)


# ---------------------------------------------------------------------------
# Model tests
# ---------------------------------------------------------------------------

class TestLinkModel(TestCase):

    def test_generate_short_code_uniqueness(self):
        """100 generated codes must all be distinct."""
        codes = {Link.generate_short_code() for _ in range(100)}
        self.assertEqual(len(codes), 100)

    def test_generate_short_code_length_and_charset(self):
        """Generated code is exactly 6 alphanumeric characters."""
        import string
        code = Link.generate_short_code()
        self.assertEqual(len(code), 6)
        allowed = set(string.ascii_letters + string.digits)
        self.assertTrue(all(c in allowed for c in code))

    def test_total_clicks_count(self):
        """total_clicks() reflects the number of Click rows for the link."""
        link = _make_link()
        self.assertEqual(link.total_clicks(), 0)
        Click.objects.create(link=link)
        Click.objects.create(link=link)
        self.assertEqual(link.total_clicks(), 2)


# ---------------------------------------------------------------------------
# Home view tests
# ---------------------------------------------------------------------------

class TestHomeView(TestCase):

    def test_home_page_loads(self):
        """GET / returns 200 and renders home.html."""
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "home.html")

    def test_create_link_redirects_to_dashboard(self):
        """Valid POST without HX-Request redirects to dashboard."""
        response = self.client.post(
            reverse("home"),
            {"original_url": "https://example.com"},
        )
        self.assertEqual(response.status_code, 302)
        link = Link.objects.get()
        self.assertRedirects(
            response,
            reverse("dashboard", kwargs={"short_code": link.short_code}),
        )

    def test_create_link_saves_to_db(self):
        """Valid POST creates exactly one Link with the submitted URL."""
        self.client.post(reverse("home"), {"original_url": "https://django.org"})
        self.assertEqual(Link.objects.count(), 1)
        self.assertEqual(Link.objects.get().original_url, "https://django.org")

    def test_htmx_returns_partial(self):
        """POST with HX-Request header returns the link_created partial."""
        response = self.client.post(
            reverse("home"),
            {"original_url": "https://example.com"},
            HTTP_HX_REQUEST="true",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "partials/link_created.html")
        self.assertNotContains(response, "<html")

    def test_invalid_url_does_not_create_link(self):
        """POST with a non-URL value fails validation and creates no Link."""
        response = self.client.post(reverse("home"), {"original_url": "not-a-url"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Link.objects.count(), 0)


# ---------------------------------------------------------------------------
# Redirect view tests
# ---------------------------------------------------------------------------

class TestRedirectView(TestCase):

    @patch("apps.shortener.services.requests.get")
    def test_redirect_creates_click(self, mock_get):
        """Visiting /<short_code>/ returns 302 and records one Click."""
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"status": "success", "country": "Germany", "city": "Berlin"},
        )
        link = _make_link()
        response = self.client.get(
            reverse("redirect_link", kwargs={"short_code": link.short_code}),
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, link.original_url, fetch_redirect_response=False)
        self.assertEqual(Click.objects.filter(link=link).count(), 1)

    def test_redirect_invalid_code_returns_404(self):
        """Unknown short_code returns 404."""
        response = self.client.get(
            reverse("redirect_link", kwargs={"short_code": "xxxxxx"}),
        )
        self.assertEqual(response.status_code, 404)

    @patch("apps.shortener.services.requests.get")
    def test_redirect_records_browser_and_device(self, mock_get):
        """Click row contains browser family and device_type after redirect."""
        mock_get.return_value = MagicMock(
            status_code=200,
            json=lambda: {"status": "success", "country": "US", "city": "NY"},
        )
        link = _make_link()
        self.client.get(
            reverse("redirect_link", kwargs={"short_code": link.short_code}),
            HTTP_USER_AGENT=(
                "Mozilla/5.0 (Linux; Android 10; SM-G975F) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Mobile Safari/537.36"
            ),
        )
        click = Click.objects.get(link=link)
        self.assertEqual(click.device_type, Click.DeviceType.MOBILE)
        self.assertNotEqual(click.browser, "")


# ---------------------------------------------------------------------------
# Dashboard view tests
# ---------------------------------------------------------------------------

class TestDashboardView(TestCase):

    def _create_click(self, link: Link, **kwargs) -> Click:
        defaults = {"device_type": Click.DeviceType.DESKTOP, "country": "US"}
        defaults.update(kwargs)
        return Click.objects.create(link=link, **defaults)

    def test_dashboard_loads(self):
        """GET /dashboard/<code>/ returns 200 and renders dashboard.html."""
        link = _make_link()
        response = self.client.get(
            reverse("dashboard", kwargs={"short_code": link.short_code}),
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "dashboard.html")

    def test_dashboard_404_for_missing_link(self):
        """Dashboard returns 404 for an unknown short_code."""
        response = self.client.get(
            reverse("dashboard", kwargs={"short_code": "xxxxxx"}),
        )
        self.assertEqual(response.status_code, 404)

    def test_dashboard_shows_chart_data(self):
        """Context contains clicks_by_day, clicks_by_country, clicks_by_device."""
        link = _make_link()
        self._create_click(link)
        response = self.client.get(
            reverse("dashboard", kwargs={"short_code": link.short_code}),
        )
        self.assertIn("clicks_by_day", response.context)
        self.assertIn("clicks_by_country", response.context)
        self.assertIn("clicks_by_device", response.context)
        self.assertEqual(len(response.context["clicks_by_day"]), 1)

    def test_click_table_returns_partial(self):
        """HTMX click_table endpoint returns click_table partial, not full page."""
        link = _make_link()
        self._create_click(link, browser="Firefox")
        response = self.client.get(
            reverse("click_table", kwargs={"short_code": link.short_code}),
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "partials/click_table.html")
        self.assertNotContains(response, "<html")
        self.assertContains(response, "Firefox")

    def test_click_table_empty_state(self):
        """click_table shows empty message when there are no clicks."""
        link = _make_link()
        response = self.client.get(
            reverse("click_table", kwargs={"short_code": link.short_code}),
        )
        self.assertContains(response, "Кликов пока нет")
