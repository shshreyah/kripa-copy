from django.conf import settings


MAP_QUERY = "Majheripatan%2C+Pokhara%2C+Kaski%2C+Nepal"
DEFAULT_CONTACT = {
    "address": "Majheripatan, Pokhara, Kaski, Nepal",
    "phones": [{"href": "+9779846058126", "label": "9846058126"}],
    "email": "kreepagroup@gmail.com",
    "map_url": f"https://www.google.com/maps/search/?api=1&query={MAP_QUERY}",
    "map_embed_url": f"https://maps.google.com/maps?q={MAP_QUERY}&z=15&output=embed",
}


def company_contact():
    return DEFAULT_CONTACT | getattr(settings, "KRIPA_WEBSITE_CONTACT", {})
