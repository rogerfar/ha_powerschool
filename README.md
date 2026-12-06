# PowerSchool for Home Assistant

A custom integration that brings your children's PowerSchool grades into Home Assistant.

> **Status: early development.** Signing in to a real PowerSchool server is not
> implemented yet. Use the `demo` server to try the entities with sample data.

## What you get

For each student on the parent account, a device with:

| Entity | Type | Description |
| -- | -- | -- |
| *Course name* | Sensor (%) | Current percentage in the course. Attributes: letter grade, teacher, period, term, missing assignments. |
| Missing assignments | Sensor | Missing assignments across all courses. |
| Has missing assignments | Binary sensor (problem) | On when anything is missing; good for notifications. |

New courses (for example at the start of a term) are added automatically. Data is refreshed hourly.

## Installation (HACS)

1. In HACS, open the menu → **Custom repositories**, add `https://github.com/rogerfar/ha_powerschool` as an **Integration**.
2. Install **PowerSchool** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → PowerSchool**.
4. Enter your district's PowerSchool server (e.g. `yourdistrict.powerschool.com`), and the parent portal username and password.

Districts that sign in through Google, Microsoft or Clever (SSO) are not supported.

## Development

Open the repository in the VS Code devcontainer and run `scripts/develop` to start Home Assistant on port 8123 with this integration loaded. Add the integration with server `demo` to get sample data. Run `scripts/lint` before committing.

The PowerSchool-specific code lives in `custom_components/ha_powerschool/api.py`: `_async_login` and `_async_fetch_grades` are the two methods left to implement.
