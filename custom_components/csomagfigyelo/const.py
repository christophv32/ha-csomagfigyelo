"""Constants for the Magyar csomagfigyelő integration."""
from __future__ import annotations

DOMAIN = "csomagfigyelo"
VERSION = "0.1.0"

CONF_IMAP_ENTRIES = "imap_entries"
CONF_SETUP_IMAP = "setup_imap"
CONF_SHOW_CODES = "show_codes"

EVENT_IMAP = "imap_content"
EVENT_PARCEL = f"{DOMAIN}_esemeny"
CARD_URL = f"/{DOMAIN}/csomagfigyelo-card.js"

SERVICE_RECEIVED = "atvettem"
SERVICE_TEST = "teszt"

# The IMAP integration passes on only the first 2048 characters of a mail, and most
# couriers send large HTML mails. This template (evaluated on the full text) cuts out
# the markup, so the useful part fits.
IMAP_TEMPLATE = (
    r"{{ ((text | regex_findall('(?:parcel_id=\\d+|shippingRole=\\w+)') | join(' ')) ~ ' ' ~ "
    r"(text | regex_replace('(?is)<(style|script|head)\\b.*?</\\1>', ' ') "
    r"| regex_replace('(?s)<[^>]+>', ' ') | regex_replace('\\s+', ' ')))[:8000] }}"
)
