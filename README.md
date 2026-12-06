# PowerSchool for Home Assistant

Brings your children's grades from a PowerSchool parent portal into Home
Assistant: the current grade in every course and the number of missing
assignments per student.

> **Status: early development.** PowerSchool has no public API for parents,
> so the integration signs in to the classic parent portal and reads its
> pages. It has been checked against Rocky View Schools only; other districts
> may lay out their pages differently. Enter `demo` as the server to try it
> with sample data.

## Installation

### Marketplace (custom repository)

1. In Home Assistant, open the Marketplace, choose **Custom repositories** and
   add `https://github.com/rogerfar/ha_powerschool` with the category
   **Integration**.
2. Install **PowerSchool** and restart Home Assistant.

### Manual

Copy `custom_components/ha_powerschool` into the `custom_components` folder of
your Home Assistant configuration and restart Home Assistant.

## Configuration

Go to **Settings → Devices & services → Add integration** and pick
**PowerSchool**.

| Field | What to enter |
| --- | --- |
| Server | Your district's PowerSchool address, for example `district.powerschool.com`. Pasting the full login page URL works too. Enter `demo` to get sample data. |
| Username | The parent portal username. |
| Password | The parent portal password. |

Each parent account is added once. When PowerSchool rejects the saved password,
Home Assistant asks you to sign in again.

Accounts that sign in through Google, Microsoft or Clever (single sign-on)
are not supported.

## What you get

Each student on the account becomes a device, with these sensors:

| Sensor | Example | Notes |
| --- | --- | --- |
| Missing assignments | `2` | Total across all courses. |
| *Course* grade | `Advancing`, `B+` | The grade: a letter, or a proficiency level by name. The `code` attribute has it as PowerSchool shows it (`ADV`). Unknown until the course has a grade. |
| *Course* percentage | `85 %` | The percentage PowerSchool shows, or an estimate from the proficiency level (see below). Created once the course has either. |

### Proficiency levels

Districts with standards-based grading show codes instead of percentages.
These are Rocky View Schools' levels, best to worst, with the percentage
ranges from the division's high-school parent guide:

| Code | Shown as | Range | Percentage sensor |
| --- | --- | --- | --- |
| MAS | Mastering | 90–100 | 95 % |
| ADV | Advancing | 80–89 | 85 % |
| PRG | Progressing | 70–79 | 75 % |
| EMG | Emerging | 60–69 | 65 % |
| BEG | Beginning | 50–59 | 55 % |
| LIM | Limited | 40–49 | 45 % |
| NM | Not Meeting Outcome | 0–39 | 20 % |
| IE | Insufficient Evidence | – | unknown |

The percentage from a level is the middle of its range, an estimate: the
sensor's `estimated` attribute is `true` and `range` holds the range. The K-9
guide uses the same levels but no percentages, so for K-9 it is only a guide
to the order. A percentage PowerSchool shows itself is always used as is.

The course sensors carry `teacher`, `period` and `term` attributes. Sensors
for new students and courses are added automatically. A course the student
is no longer enrolled in becomes unavailable. A student who leaves the
account can then be removed from the device page.

Data is refreshed once an hour. To refresh sooner, call the
`homeassistant.update_entity` action on one of the sensors.

## Removing the integration

Go to **Settings → Devices & services → PowerSchool**, open the menu (⋮) on
the account and choose **Delete**. Then remove the repository from the
Marketplace if you installed it from there.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md). Open the repository in VS Code with the devcontainer (**Reopen in Container**), then run
`scripts/develop` to start a Home Assistant instance with the integration
loaded on <http://localhost:8123>. `scripts/lint` formats and checks the code.

## Disclaimer

This project is not affiliated with or endorsed by PowerSchool.
