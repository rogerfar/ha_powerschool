"""Constants for ha_powerschool."""

from datetime import timedelta
from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "ha_powerschool"
ATTRIBUTION = "Data provided by PowerSchool"

CONF_SERVER_URL = "server_url"

# Entering this as the server URL makes the client return built-in sample data,
# so entities and dashboards can be developed without a real PowerSchool login.
DEMO_SERVER = "demo"

DEFAULT_SCAN_INTERVAL = timedelta(hours=1)
