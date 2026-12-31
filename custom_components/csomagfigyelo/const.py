"""Constants for the Magyar csomagfigyelő integration."""
from __future__ import annotations

DOMAIN = "csomagfigyelo"
VERSION = "0.9.3"

CONF_IMAP_ENTRIES = "imap_entries"
CONF_SETUP_IMAP = "setup_imap"
CONF_SHOW_CODES = "show_codes"
CONF_FORWARDERS = "forwarders"
CONF_TENANT = "tenant"
CONF_ACCOUNT = "m365_account"
CONF_ACCOUNT_NAME = "m365_name"

ENTRA_URL = "https://entra.microsoft.com/"
PERSONAL_ACCOUNTS = "consumers"  # what Microsoft uses in the place of the tenant

EVENT_IMAP = "imap_content"
EVENT_PARCEL = f"{DOMAIN}_esemeny"
EVENT_SENT = f"{DOMAIN}_feladott"
CARD_URL = f"/{DOMAIN}/csomagfigyelo-card.js"

SERVICE_RECEIVED = "atvettem"
SERVICE_TEST = "teszt"
SERVICE_OLD_MAILS = "regi_levelek"
SERVICE_MESSAGE = "uzenet"

ISSUE_MISSING_IMAP = "missing_imap"
ISSUE_UNKNOWN_FORWARDER = "unknown_forwarder"
ISSUE_UNREADABLE = "unreadable_mailbox"

IMAP_TEMPLATE_KEY = "custom_event_data_template"

# The IMAP integration passes on only the first 2048 characters of a mail, and most
# couriers send large HTML mails. This template (evaluated on the full text) cuts out
# the markup, so the useful part fits. It keeps <name@example.com>, which is the original
# sender in a forwarded mail.
IMAP_TEMPLATE = (
    r"{{ ((text | regex_findall('(?:parcel_id=\\d+|shippingRole=\\w+)') | join(' ')) ~ ' ' ~ "
    r"(text | regex_replace('(?is)<(style|script|head)\\b.*?</\\1>', ' ') "
    r"| regex_replace('(?s)<(?![\\w.+-]+@[\\w.-]+>)[^>]+>', ' ') | regex_replace('\\s+', ' ')))[:8000] }}"
)
# the template of 0.1.0, replaced on update
OLD_IMAP_TEMPLATE = (
    r"{{ ((text | regex_findall('(?:parcel_id=\\d+|shippingRole=\\w+)') | join(' ')) ~ ' ' ~ "
    r"(text | regex_replace('(?is)<(style|script|head)\\b.*?</\\1>', ' ') "
    r"| regex_replace('(?s)<[^>]+>', ' ') | regex_replace('\\s+', ' ')))[:8000] }}"
)
