"""
PowerSchool parent portal client.

PowerSchool has no public API for parents, so this signs in like a browser and
reads the guardian pages. It should move to its own library on PyPI and be
listed in manifest.json "requirements" before the integration is published.
"""

from __future__ import annotations

import asyncio
import html
import re
import socket
from dataclasses import replace
from html.parser import HTMLParser

import aiohttp

from .const import DEMO_SERVER
from .models import Course, PowerSchoolData, Student

REQUEST_TIMEOUT = 30


class PowerSchoolError(Exception):
    """General PowerSchool client error."""


class PowerSchoolCommunicationError(PowerSchoolError):
    """The server could not be reached or returned an unexpected response."""


class PowerSchoolAuthenticationError(PowerSchoolError):
    """The credentials were rejected."""


class PowerSchoolNotSupportedError(PowerSchoolError):
    """The server's login method is not supported (yet)."""


def normalize_server_url(value: str) -> str:
    """Turn input like 'district.powerschool.com/public' into a base URL."""
    value = value.strip().rstrip("/")
    if value.lower() == DEMO_SERVER:
        return DEMO_SERVER
    if not value.startswith(("http://", "https://")):
        value = f"https://{value}"
    # Users often paste the login page URL; keep only scheme + host.
    scheme, _, rest = value.partition("://")
    host = rest.split("/", 1)[0].lower()
    return f"{scheme.lower()}://{host}"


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
    def server_url(self) -> str:
        """Return the normalized server URL."""
        return self._server_url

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

    async def _async_request(
        self, method: str, path: str, data: dict[str, str] | None = None
    ) -> tuple[str, str]:
        """Send a request; return (final URL path, body text)."""
        try:
            async with (
                asyncio.timeout(REQUEST_TIMEOUT),
                self._session.request(
                    method, f"{self._server_url}{path}", data=data
                ) as response,
            ):
                response.raise_for_status()
                return response.url.path, await response.text()
        except TimeoutError as err:
            msg = f"Timed out connecting to {self._server_url}"
            raise PowerSchoolCommunicationError(msg) from err
        except (aiohttp.ClientError, socket.gaierror) as err:
            msg = f"Error connecting to {self._server_url}: {err}"
            raise PowerSchoolCommunicationError(msg) from err

    async def _async_login(self) -> None:
        """
        Log in through the classic parent portal form and keep the cookies.

        The sign-in page (/public/) posts LoginForm to /guardian/home.html. Its
        script (signin-script.js, doPCASLogin) sends the password unhashed in
        "pw", "dbpw" and "ldappassword"; the hidden fields are copied as served.
        A failed login lands back on a page with the login form.
        """
        _, login_page = await self._async_request("get", "/public/")
        if 'id="signin-guardian-saml-login" value="1"' in login_page:
            msg = "This server signs parents in with single sign-on"
            raise PowerSchoolNotSupportedError(msg)
        form = _parse_login_form(login_page)
        if form is None:
            msg = "The sign-in page has no parent login form"
            raise PowerSchoolNotSupportedError(msg)

        form.update(
            {
                "account": self._username,
                "pw": self._password,
                "dbpw": self._password,
                "ldappassword": self._password,
                "translatorpw": "",
            }
        )
        path, body = await self._async_request("post", "/guardian/home.html", form)
        if not path.startswith("/guardian/") or 'id="LoginForm"' in body:
            msg = "PowerSchool rejected the username or password"
            raise PowerSchoolAuthenticationError(msg)

    async def _async_fetch_grades(self) -> PowerSchoolData:
        """
        Fetch every student's grades from the logged-in session.

        The portal shows one student at a time. Posting selected_student_id to
        home.html (what the student tabs do) switches the session's student and
        returns that student's Grades and Attendance page; missingasmts.html
        then lists the missing assignments for the same student. So students
        are fetched one after another, never in parallel.
        """
        _, home = await self._async_request("get", "/guardian/home.html")
        students: dict[str, Student] = {}
        for student_id, first_name in _parse_student_tabs(home):
            _, page = await self._async_request(
                "post",
                "/guardian/home.html",
                {"selected_student_id": student_id},
            )
            _, missing_page = await self._async_request(
                "get", "/guardian/missingasmts.html"
            )
            missing = _parse_missing_assignments(missing_page)
            courses = {
                course.id: replace(
                    course, missing_assignments=missing.get(course.name, 0)
                )
                for course in _parse_courses(page)
            }
            school = _PRINT_SCHOOL_RE.search(page)
            students[student_id] = Student(
                id=student_id,
                name=first_name,
                school=_text(school.group(1)) if school else None,
                courses=courses,
            )
        return PowerSchoolData(students=students)


class _LoginFormParser(HTMLParser):
    """Collect the input fields of the page's LoginForm."""

    def __init__(self) -> None:
        super().__init__()
        self.fields: dict[str, str] | None = None
        self._in_form = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "form" and values.get("id") == "LoginForm":
            self._in_form = True
            self.fields = {}
        elif tag == "input" and self._in_form and self.fields is not None:
            name = values.get("name")
            if name:
                self.fields[name] = values.get("value") or ""

    def handle_endtag(self, tag: str) -> None:
        if tag == "form":
            self._in_form = False


def _parse_login_form(page: str) -> dict[str, str] | None:
    """Return the LoginForm's fields and default values, or None if absent."""
    parser = _LoginFormParser()
    parser.feed(page)
    return parser.fields


# Patterns for the classic guardian pages (checked against PowerSchool as served
# by Rocky View Schools, December 2026). Regular expressions on HTML are fragile;
# keep them here, next to the pages they describe.
_STUDENT_TAB_RE = re.compile(
    r"""href=["']javascript:switchStudent\((\d+)\);?["'][^>]*>(.*?)</a>""", re.DOTALL
)
_PRINT_SCHOOL_RE = re.compile(
    r"""id=["']print-school["'][^>]*>.*?<span>(.*?)</span>""", re.DOTALL
)
_COURSE_ROW_RE = re.compile(
    r"""<tr[^>]*\sid=["']ccid_(\d+)["'][^>]*>(.*?)</tr>""", re.DOTALL
)
_CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL)
_COURSE_CELL_RE = re.compile(
    r"""<td[^>]*class=["'][^"']*text-align-start[^"']*["'][^>]*>(.*?)(?:&nbsp;|<)""",
    re.DOTALL,
)
_TEACHER_RE = re.compile(
    r"""<a[^>]*href=["']mailto:[^>]*>\s*Email\s+(.*?)</a>""", re.DOTALL
)
_SCORE_LINK_RE = re.compile(
    r"""<a[^>]*href=["']scores\.html\?([^"']*)["'][^>]*>(.*?)</a>""", re.DOTALL
)
_PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%?\s*$")
_MISSING_ROW_RE = re.compile(
    r"<tr>\s*<td>(.*?)</td>\s*<td>\s*\d{1,2}/\d{1,2}/\d{4}\s*</td>", re.DOTALL
)
_TAG_RE = re.compile(r"<[^>]+>")
_NO_GRADE = {"", "--", "[ i ]", "[i]"}


def _text(fragment: str) -> str:
    """Strip tags and entities from an HTML fragment and tidy whitespace."""
    return " ".join(html.unescape(_TAG_RE.sub(" ", fragment)).split())


def _parse_student_tabs(page: str) -> list[tuple[str, str]]:
    """Return (student ID, first name) for each student tab, in page order."""
    students: dict[str, str] = {}
    for student_id, name in _STUDENT_TAB_RE.findall(page):
        students.setdefault(student_id, _text(name))
    return list(students.items())


def _parse_grade(fragment: str) -> tuple[str | None, float | None]:
    """
    Split a score link's text into (grade, percent).

    Districts show a letter ("B+"), a letter and a percentage ("B+ 87"), a
    percentage alone, or a proficiency code ("PRG"). "[ i ]" means no grade yet.
    """
    value = _text(fragment)
    if value in _NO_GRADE:
        return None, None
    percent_match = _PERCENT_RE.search(value)
    if percent_match is None:
        return value, None
    grade = value[: percent_match.start()].strip() or None
    return grade, float(percent_match.group(1))


def _parse_courses(page: str) -> list[Course]:
    """Return the courses on a student's Grades and Attendance page."""
    courses: list[Course] = []
    for course_id, row in _COURSE_ROW_RE.findall(page):
        name_match = _COURSE_CELL_RE.search(row)
        if name_match is None:
            continue
        cells = _CELL_RE.findall(row)
        teacher = _TEACHER_RE.search(row)
        grade, percent, term = None, None, None
        # One link per term column (Q1, S1, Y1...). Keep the last graded one,
        # which is the most recent or the year-to-date grade.
        for query, label in _SCORE_LINK_RE.findall(row):
            link_grade, link_percent = _parse_grade(label)
            if link_grade is None and link_percent is None:
                continue
            grade, percent = link_grade, link_percent
            term = _query_value(query, "fg")
        courses.append(
            Course(
                id=course_id,
                name=_text(name_match.group(1)),
                teacher=_text(teacher.group(1)) if teacher else None,
                period=_text(cells[0]) if cells else None,
                term=term,
                percent=percent,
                letter_grade=grade,
            )
        )
    return courses


def _query_value(query: str, key: str) -> str | None:
    """Return one value from a link's query string."""
    for part in html.unescape(query).split("&"):
        name, _, value = part.partition("=")
        if name == key:
            return value or None
    return None


def _parse_missing_assignments(page: str) -> dict[str, int]:
    """Return the number of missing assignments per course name."""
    counts: dict[str, int] = {}
    for course in _MISSING_ROW_RE.findall(page):
        name = _text(course)
        counts[name] = counts.get(name, 0) + 1
    return counts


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
