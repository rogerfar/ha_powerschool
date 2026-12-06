"""Constants for the PowerSchool integration."""

from datetime import timedelta
from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "ha_powerschool"

CONF_SERVER_URL = "server_url"

# Entering this as the server URL makes the client return built-in sample data,
# so entities and dashboards can be developed without a real PowerSchool login.
DEMO_SERVER = "demo"

# Grades change a few times a week at most; once an hour is plenty and keeps
# load on the district's server low.
SCAN_INTERVAL = timedelta(hours=1)
