"""PowerSchool parent portal client."""

from __future__ import annotations

import socket

import aiohttp

from .const import DEMO_SERVER
from .models import Course, PowerSchoolData, Student

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)


class PowerSchoolError(Exception):
    """General PowerSchool client error."""


class PowerSchoolCommunicationError(PowerSchoolError):
    """The server could not be reached or returned an unexpected response."""


class PowerSchoolAuthenticationError(PowerSchoolError):
    """The credentials were rejected."""


class PowerSchoolNotSupportedError(PowerSchoolError):
    """The server's login method is not supported (yet)."""


def normalize_server_url(value: str) -> str:
    """Turn user input like 'district.powerschool.com/public' into a base URL."""
    value = value.strip().rstrip("/")
    if value.lower() == DEMO_SERVER:
        return DEMO_SERVER
    if not value.startswith(("http://", "https://")):
        value = f"https://{value}"
    # Users often paste the login page URL; keep only scheme + host.
    scheme, _, rest = value.partition("://")
    host = rest.split("/", 1)[0]
    return f"{scheme}://{host}"


class PowerSchoolClient:
    """Logs in to a district's PowerSchool server and fetches grades."""

    def __init__(
        self,
        server_url: str,
        username: str,
        password: str,
        session: aiohttp.ClientSession,
    ) -> None:
        """Initialize the client."""
        self._server_url = normalize_server_url(server_url)
        self._username = username
        self._password = password
        self._session = session

    @property
    def is_demo(self) -> bool:
        """Return True when the client serves built-in sample data."""
        return self._server_url == DEMO_SERVER

    async def async_validate(self) -> None:
        """Check that the server is reachable and the credentials work."""
        if self.is_demo:
            return
        await self._async_login()

    async def async_get_data(self) -> PowerSchoolData:
        """Fetch all students and their current grades."""
        if self.is_demo:
            return _demo_data()
        await self._async_login()
        return await self._async_fetch_grades()

    async def _async_login(self) -> None:
        """
        Log in and keep the session cookies.

        TODO: implement once the district's login flow is known. Capture it with
        browser DevTools (Network tab, "Preserve log") while signing in, then:
          * Classic parent portal: GET {server}/public/, read the hidden form
            fields, POST them back to {server}/guardian/home.html with the
            account and password fields. Raise PowerSchoolAuthenticationError if
            the response is the login page again.
          * SSO (Google / Microsoft / Clever): redirects to another host. Much
            harder to automate; raise PowerSchoolNotSupportedError for now.
        """
        try:
            async with self._session.get(
                f"{self._server_url}/public/", timeout=REQUEST_TIMEOUT
            ) as response:
                response.raise_for_status()
        except TimeoutError as err:
            msg = f"Timed out connecting to {self._server_url}"
            raise PowerSchoolCommunicationError(msg) from err
        except (aiohttp.ClientError, socket.gaierror) as err:
            msg = f"Error connecting to {self._server_url}: {err}"
            raise PowerSchoolCommunicationError(msg) from err

        msg = "Logging in to a real PowerSchool server is not implemented yet"
        raise PowerSchoolNotSupportedError(msg)

    async def _async_fetch_grades(self) -> PowerSchoolData:
        """
        Fetch students and grades from the logged-in session.

        TODO: implement from the captured traffic. Map each student to a Student
        and each class row to a Course, using PowerSchool's own IDs for `id`.
        """
        raise NotImplementedError


def _demo_data() -> PowerSchoolData:
    """Sample data used when the server URL is 'demo'."""
    return PowerSchoolData(
        students={
            "1001": Student(
                id="1001",
                name="Alex",
                school="Demo Middle School",
                grade_level="7",
                courses={
                    "s-201": Course(
                        id="s-201",
                        name="Mathematics 7",
                        teacher="Ms. Rivera",
                        period="1",
                        term="S1",
                        percent=91.5,
                        letter_grade="A-",
                    ),
                    "s-202": Course(
                        id="s-202",
                        name="Science 7",
                        teacher="Mr. Chen",
                        period="2",
                        term="S1",
                        percent=78.0,
                        letter_grade="C+",
                        missing_assignments=2,
                    ),
                },
            ),
            "1002": Student(
                id="1002",
                name="Sam",
                school="Demo Elementary",
                grade_level="4",
                courses={
                    "s-301": Course(
                        id="s-301",
                        name="Language Arts 4",
                        teacher="Mrs. Patel",
                        term="S1",
                        percent=88.0,
                        letter_grade="B+",
                    ),
                },
            ),
        }
    )
