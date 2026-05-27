"""
Business-logic services for the shortener app.

Kept separate from views to make unit-testing straightforward.
"""
import logging
import threading

import requests

from apps.shortener.models import Click

logger = logging.getLogger(__name__)

_GEO_API = "http://ip-api.com/json/{ip}?fields=country,city,status"
_GEO_TIMEOUT = 2  # seconds


def parse_user_agent(request) -> dict:
    """Return browser family and device type derived from django-user-agents.

    Falls back to safe defaults when the middleware attribute is absent.
    """
    ua = getattr(request, "user_agent", None)
    if ua is None:
        return {"browser": "", "device_type": Click.DeviceType.DESKTOP}

    if ua.is_bot:
        device_type = Click.DeviceType.BOT
    elif ua.is_mobile:
        device_type = Click.DeviceType.MOBILE
    elif ua.is_tablet:
        device_type = Click.DeviceType.TABLET
    else:
        device_type = Click.DeviceType.DESKTOP

    return {
        "browser": ua.browser.family,
        "device_type": device_type,
    }


def get_geo_info(ip_address: str) -> dict:
    """Look up country and city for *ip_address* via ip-api.com.

    Returns empty strings on any error (timeout, bad response, etc.).
    Never raises — callers must not be blocked by this function.
    """
    empty = {"country": "", "city": ""}
    if not ip_address or ip_address in ("127.0.0.1", "::1"):
        return empty
    try:
        resp = requests.get(
            _GEO_API.format(ip=ip_address),
            timeout=_GEO_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") != "success":
            return empty
        return {
            "country": data.get("country", ""),
            "city": data.get("city", ""),
        }
    except Exception:
        logger.debug("GeoIP lookup failed for %s", ip_address, exc_info=True)
        return empty


def get_client_ip(request) -> str | None:
    """Extract the real client IP, honouring X-Forwarded-For."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _update_click_geo(click_id: int, ip_address: str) -> None:
    """Background worker: fetch geo data and patch the Click row."""
    geo = get_geo_info(ip_address)
    if geo["country"] or geo["city"]:
        Click.objects.filter(id=click_id).update(**geo)


def record_click(link, request) -> None:
    """Create a Click for *link* and start a background geo-lookup.

    The redirect response is never held waiting for the GeoIP API.
    """
    ua_info = parse_user_agent(request)
    ip = get_client_ip(request)

    click = Click.objects.create(
        link=link,
        ip_address=ip,
        browser=ua_info["browser"],
        device_type=ua_info["device_type"],
        referrer=request.META.get("HTTP_REFERER", "")[:2000],
    )

    if ip:
        threading.Thread(
            target=_update_click_geo,
            args=(click.id, ip),
            daemon=True,
        ).start()
