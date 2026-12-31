# Local Time Tracker

**See where your Windows time goes — without sending your activity anywhere.**

[![Latest release](https://img.shields.io/github/v/release/HafidIdrissi/Time-Tracker?display_name=tag&sort=semver)](https://github.com/HafidIdrissi/Time-Tracker/releases/latest)
[![Release downloads](https://img.shields.io/github/downloads/HafidIdrissi/Time-Tracker/total)](https://github.com/HafidIdrissi/Time-Tracker/releases)
[![Tests](https://github.com/HafidIdrissi/Time-Tracker/actions/workflows/tests.yml/badge.svg)](https://github.com/HafidIdrissi/Time-Tracker/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-4f46e5.svg)](LICENSE)
[![Platform: Windows](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078d4.svg)](#requirements)

> **Windows testers wanted — v1.3.0**
>
> Use Windows 10 or 11? Try [Local Time Tracker v1.3.0](https://github.com/HafidIdrissi/Time-Tracker/releases/tag/v1.3.0) and share a short report about installation, tracking accuracy, and ease of use. No coding experience needed.
>
> **[See the one-day test guide and leave feedback](https://github.com/HafidIdrissi/Time-Tracker/discussions/2).** Shorter tests are welcome. Please keep personal activity databases, reports, and private window titles out of your feedback.

> **Contributors welcome!**
>
> Choose an open, unassigned [good first issue](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22good%20first%20issue%22) for documentation, report accessibility or focused Python work. Browse [help wanted tasks](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22help%20wanted%22) for desktop, analytics, exports and Windows packaging improvements.
>
> **New to open source?** Find a task by skill in [Choose your first contribution](#choose-your-first-contribution). Python core work can be developed without a Windows desktop; native UI and live-tracking checks require Windows.
>
> Read the [claiming process](CONTRIBUTING.md#find-and-claim-an-issue), choose one task, and comment with a short plan before starting.

Local Time Tracker is a free, open-source Windows application that automatically
measures time spent in applications and browser tabs. Your activity stays in a
local SQLite database: no account, no cloud service, no advertising, and no
telemetry.

### [Download Local Time Tracker for Windows](https://github.com/HafidIdrissi/Time-Tracker/releases/latest)

New to the app? Follow the [five-minute first-run guide](docs/FIRST_RUN.md).

Download the `LocalTimeTracker-Setup-<version>-x64.exe` installer from the
latest release. A SHA-256 checksum is published beside every installer.

## Desktop screenshots

Sanitized captures from a synthetic demonstration database. No real names,
paths, or private window titles are shown.

![Local Time Tracker dashboard with live activity, today metrics, and recent activity](assets/dashboard-preview.png)

![Local Time Tracker usage analysis with hourly chart, categories, applications, and browser tabs](assets/usage-analysis-preview.png)

![Local Time Tracker offline activity report](assets/report-preview.svg)

## Why Local Time Tracker?

- **Private by design:** activity is stored only on your Windows computer.
- **Automatic:** tracks the foreground application, window title, browser tab,
  and idle periods without manual timers.
- **Useful at a glance:** see daily and seven-day summaries, charts, categories,
  applications, and browser tabs.
- **Offline:** the desktop application and generated HTML reports work without
  an internet connection.
- **Open source:** inspect, modify, and distribute the application under the MIT
  License.

Local Time Tracker is deliberately focused: a straightforward Windows desktop
application for people who want useful activity insights without creating an
account or operating a server.
### Choosing How to Run Time-Tracker (Windows)

Choose the setup mode that best fits your workflow:

| Feature / Consideration | Standard Installer (`.exe`) | Portable ZIP (`.zip`) | Run from Source |
| :--- | :--- | :--- | :--- |
| **Best For** | Daily desktop use with Start Menu shortcut | USB drives / isolated folders | Developers & contributors |
| **Prerequisites** | 64-bit Windows | 64-bit Windows | 64-bit Windows, Python 3.11+, `.venv` |
| **Admin Rights Required?** | No (per-user install) | No | No |
| **Setup Action** | Run setup wizard | Extract to a writable folder | Clone repo, set up venv & requirements |
| **How to Launch** | Start Menu / Desktop shortcut | Run `LocalTimeTracker.exe` in extracted folder | Run via terminal within virtual environment |
| **Data & Config Storage** | Standard app data directory | Inside extracted application directory | Local repository workspace |
| **Uninstall Method** | Windows Settings / Add or remove programs | Delete extracted folder | Delete repository directory |
| **Auto-Updates** | Manual download per release | Manual download per release | `git pull` |

> **Note:**
> - Packaged releases (`.exe` installer and `.zip` portable) run standalone and do **not** require Python to be installed.
> - Do not run multiple installation modes simultaneously.
> - For step-by-step setup walkthroughs, refer to the [Quick Start](#quick-start) section and [First Run Guide](docs/FIRST_RUN.md).
## Quick start

1. Open the [latest release](https://github.com/HafidIdrissi/Time-Tracker/releases/latest).
2. Download the Windows installer and `SHA256SUMS.txt`.
3. Optionally [verify the installer checksum](#verify-the-windows-installer-checksum).
4. Run the installer and open **Local Time Tracker** from the Start menu.

The application starts tracking automatically. Switch between a few
applications, then open **Usage analysis** to see the results.

### Verify the Windows installer checksum

Before you run the installer, you can confirm the download was not corrupted or
tampered with by comparing its SHA-256 hash to the published `SHA256SUMS.txt`
file from the same release.

In PowerShell, from the folder that contains both files:

```powershell
# Example file name pattern for the latest release (replace <version> with the
# version shown on the Releases page, e.g. 1.3.0):
#   LocalTimeTracker-Setup-<version>-x64.exe
#   SHA256SUMS.txt

Get-FileHash .\LocalTimeTracker-Setup-<version>-x64.exe -Algorithm SHA256
Get-Content .\SHA256SUMS.txt
```

- If the hash printed by `Get-FileHash` matches the hash listed for that installer
  in `SHA256SUMS.txt`, the file matches the published release artifact.
- If the hashes differ, do not run the installer. Re-download both files from the
  [latest release](https://github.com/HafidIdrissi/Time-Tracker/releases/latest)
  and verify again.

Verification is optional, but recommended when you want extra confidence
in the binary you are about to install.

> [!NOTE]
> The current installer may be unsigned. Windows SmartScreen can therefore show
> a warning until releases are signed with a trusted Authenticode certificate.
> See [SIGNING.md](SIGNING.md) for details.

## Features

- native Windows desktop interface;
- live foreground application and window title;
- Start, Stop, and Reset controls;
- configurable sampling interval and idle threshold;
- active and idle time summaries;
- analysis for today or the last seven days;
- hourly and daily usage charts;
- rankings by category, application, and browser tab;
- support for Chrome, Edge, Firefox, Brave, Opera, and Vivaldi titles;
- standalone offline HTML reports;
- local SQLite storage with no telemetry or advertising;
- Windows installer and automated GitHub releases.

## What the tracker measures

The tracker samples the Windows foreground window at a configurable interval.
For every sample, it records:

- the foreground process name, such as `Code.exe` or `chrome.exe`;
- the foreground window title, which may contain a browser-tab title;
- the start and end time of the continuous period;
- whether Windows reported keyboard and mouse inactivity.

A new period begins when the foreground application, window title, or idle state
changes. Consecutive samples for the same window extend the current period.

### Multiple monitors and games

Windows has one foreground window for the whole desktop. Local Time Tracker
therefore follows keyboard focus, not the monitor containing the mouse pointer.

For example, a game remains recorded while it has foreground focus. Clicking
Visual Studio Code, Chrome, Search, or a Windows system panel starts a new
period. Returning focus to the game starts or resumes its period. After the
configured idle threshold, the time is recorded as idle even if the game is
still visible.

The tracker reports foreground focus; it does not claim that the user was
continuously reading or interacting with the content.

## Desktop interface

The application provides three views. Ctrl+Tab and Ctrl+Shift+Tab move between
them. Alt+D opens Dashboard, Alt+U opens Usage analysis, and Alt+R opens
Reports and data. Tab and Shift+Tab still move through the controls on the
current view. Reset has no keyboard mnemonic.

### Dashboard

- current application and window title;
- duration of the current foreground window;
- keyboard and mouse idle time;
- active time, idle time, application count, and period count for today;
- recent activity timeline with exact durations and states.

Sample interval and idle threshold are remembered in `preferences.json` in the
application data directory. Missing or invalid values fall back to one second
and three minutes. If the preference file cannot be saved, tracking still runs.

### Usage analysis

- Today, Last 7 days, and Previous 7 days views;
- total active screen time and daily average;
- longest continuous active session;
- hourly or daily stacked usage chart;
- most-used categories and applications;
- most-used browser tabs.

Previous 7 days is the seven complete local calendar days immediately before
Last 7 days. If today is 29 September, Last 7 days covers 23–29 September and
Previous 7 days covers 16–22 September. Choosing a period only changes the
analysis view; it does not start, stop, or modify tracking.

Browser titles such as `Gmail - Google Chrome` are normalized to `Gmail`, so
separate visits to the same tab are added together.

#### Longest active session

**Longest session** is the span of the joined active observations, not the
total active time recorded inside that span. Active time is the sum of the
recorded active periods. A gap of **30 seconds or less** can join active
observations; a gap of **more than 30 seconds** starts a new session. An idle
period also ends the current active session.

For example, consider this fictional UTC timeline:

| Time | Observation | Effect |
| --- | --- | --- |
| 09:00:00–09:01:00 | `Code.exe` | 60 seconds active |
| 09:01:00–09:02:00 | Chrome | 60 seconds active; switching applications does not end the session |
| 09:02:30–09:03:30 | Edge | starts exactly 30 seconds after the previous period, so it joins the session |
| 09:04:01–09:05:01 | `Code.exe` | starts 31 seconds after the previous active period, so it starts a new session |
| 09:05:01–09:06:01 | Idle | ends the active session |
| 09:06:01–09:07:01 | `Code.exe` | starts another active session after idle |

The first three active observations contain **180 seconds of active time**, but
their joined session runs from 09:00:00 to 09:03:30, so the **session span is
210 seconds (3 minutes 30 seconds)**. The 30-second gap is inside that span and
is not counted as active time. The 31-second gap starts a separate session, and
the idle period ends that session as well. Across the whole example, recorded
active time is **300 seconds (5 minutes)**, while the longest session remains
**210 seconds**.

The metric describes joined foreground observations. It does **not** establish
continuous use of one application, uninterrupted attention, or what the user
was actually doing during a recorded active period.

For the related distinction between active, idle and stopped time, see
[the active/idle/stopped guidance](https://github.com/HafidIdrissi/Time-Tracker/issues/157).
For sampling precision and short visits, see
[the sampling guidance](https://github.com/HafidIdrissi/Time-Tracker/issues/211).


### Reports and data

- generate an offline HTML report for a selected date;
- open the local reports folder;
- export recorded activity as CSV or JSON;
- back up the activity database to a file you choose;
- reset all recorded activity from the interface.

**Back up activity database** uses a SQLite snapshot, so recent committed
activity is included while tracking continues. The copy can contain sensitive
window titles. It does not include HTML reports or `config.json`. An existing
destination is replaced only after you confirm. A failed backup does not leave
a partial file in place of a successful one.

CSV and JSON exports contain `application`, `window_title`, `started_at`,
`ended_at`, `duration_seconds`, and `is_idle`. Timestamps include a timezone
offset. Titles in the export can be sensitive, and the export is written only
to the file you choose.

Reset deletes periods from the SQLite database. Previously generated HTML
reports are intentionally kept. The official uninstaller removes the local app
data directory.

### Dates and time zones

Activity timestamps are stored in UTC (`+00:00`), and CSV and JSON exports
write those stored values. Report and desktop day selection work differently:
they use the calendar of the machine's current timezone (see
[Reports and data](#reports-and-data) and
[Command-line tools](#command-line-tools)). A period close to UTC midnight can
therefore belong to a different local report date than its UTC date.

The example below uses fictional timestamps and an illustrative fixed offset of
UTC+02:00. The app itself uses your machine's real timezone, and this example
does not show daylight-saving changes.

| Stored or exported (UTC) | Local time at UTC+02:00 | Local report date |
| --- | --- | --- |
| `2026-10-06T21:30:00+00:00` | `2026-10-06T23:30:00+02:00` | October 6 |
| `2026-10-06T22:30:00+00:00` | `2026-10-07T00:30:00+02:00` | October 7 |

At UTC+02:00, the October 7 report covers the half-open UTC interval from
`2026-10-06T22:00:00+00:00` up to, but not including,
`2026-10-07T22:00:00+00:00`. A period that crosses a report boundary is
clipped to the report interval instead of being assigned only by its start
date. For example, a period from 21:30 to 22:30 UTC on October 6 adds 30
minutes to the October 6 report and 30 minutes to the October 7 report.

Only the UTC timestamps are stored. The timezone your machine used when a
period was recorded is not stored. If you change the machine's timezone,
reports and day selection for past activity follow the new local calendar, so
the same recorded period can appear under a different date. Exports are not
affected, because they contain the stored UTC values.

## Local data and privacy

Installed application data is stored under:

```text
%LOCALAPPDATA%\LocalTimeTracker\
├── data\activity.db
└── reports\
```

The installed app's personal category configuration is
`%LOCALAPPDATA%\LocalTimeTracker\config.json`. In a source checkout,
`config.json` is in the project directory. In portable mode, it is in the
extracted application folder. If no personal `config.json` exists, the app
uses the example configuration.

When run directly from the repository, the equivalent folders are inside the
project directory.

Only one desktop window can track a given `activity.db`. If the application is
already running for the same database, a second launch shows a message and
closes without recording activity. Copies that use different databases, such
as the installed, portable and source versions, are not blocked by this check.

### Portable Windows build

Releases that include a portable build provide a ZIP named
`LocalTimeTracker-<version>-portable-x64.zip`.

To use the portable build, download the ZIP from the latest release, extract
it to a folder, and run `LocalTimeTracker.exe`.

Portable mode keeps application data inside the extracted folder:

<portable-folder>\
├── data\activity.db
├── reports\
├── LocalTimeTracker.exe
├── portable.mode
└── ...

The portable build does not use `%LOCALAPPDATA%\LocalTimeTracker` for its
application data and does not create a Windows uninstall entry.

To back up a portable installation, copy the entire extracted folder,
including the `data` and `reports` directories. When moving to a newer
portable release, preserve the existing `data` directory if you want to keep
your recorded activity.

WARNING: Do not run the installed version and the portable version at the same
time. They use separate databases, so the single-copy check does not stop them,
and both versions would record the same activity.

Window and browser-tab titles can contain sensitive information such as
document names, searches, email subjects, account names, or private website
titles. Do not publish `activity.db` or personal HTML reports. The database is
not encrypted by the application; access relies on the Windows account and disk
security.

Read the complete [Privacy Policy](PRIVACY.md) and the instructions for
[reporting security issues](SECURITY.md).

Upgrading to a newer portable release while keeping your data:
[docs/PORTABLE_UPGRADE.md](docs/PORTABLE_UPGRADE.md).

## Categories

Activity is categorized with case-insensitive keywords from `config.json`. If
that file does not exist, the application uses `config.example.json`.
For the personal configuration's location in each app mode, see
[Local data and privacy](#local-data-and-privacy). The preview command below
requires `--config` and reads the exact file path you provide.

```json
{
  "default_category": "Other",
  "default_color": "#64748b",
  "categories": [
    {
      "name": "Work",
      "color": "#4f46e5",
      "keywords": ["code.exe", "github", "gmail"]
    },
    {
      "name": "Games",
      "color": "#ec4899",
      "keywords": ["steam.exe", "tslgame.exe", "pubg"]
    }
  ]
}
```

The first matching category wins, so place specific rules before broad rules.
A category may also include an optional `applications` list. When present, the
rule matches only if the application name equals one listed name
(case-insensitive) and a keyword also matches. The list must be non-empty and
contain only non-empty strings. Omit it to keep keyword-only matching. Fictional
example:

```json
{
  "name": "Design",
  "color": "#14b8a6",
  "keywords": ["mockup"],
  "applications": ["DesignTool.exe", "sketchpad.exe"]
}
```

Repeated object keys are rejected as a configuration error.
Preview one synthetic application and title without tracking or a database:

```powershell
python preview_category.py --config config.example.json --application chrome.exe --title "Fictional inbox gmail"
python preview_category.py --config config.example.json --application notes.exe --title "No matching keyword"
python preview_category.py --version
```

Invalid configuration prints a short error and returns a non-zero status. The
command does not record the title anywhere except that direct output.
Changes are reflected the next time analysis or a report loads the
configuration.

## Run from source

### Requirements

- Windows 10 or Windows 11, 64-bit;
- Python 3.11 or later;
- Git, if cloning the repository.

Clone and prepare the environment in PowerShell:

```powershell
git clone https://github.com/HafidIdrissi/Time-Tracker.git
cd Time-Tracker
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Launch the desktop application:

```powershell
python windows_app.py
```

You can also double-click `Launch Time Tracker.cmd` after creating `.venv`. A
second source window for the same project folder will not start. Do not run the
source and installed versions simultaneously: they use separate databases, so
both trackers would record the same activity.

## Command-line tools

Start the terminal-only tracker:

```powershell
python track.py
python track.py --interval 2 --idle-after 300 --database data/activity.db
```

The terminal tracker uses its own defaults and does not read
`preferences.json`. The desktop application loads its saved sampling
interval and idle threshold from `preferences.json`; missing or invalid
preferences fall back to one second and three minutes.

| Setting | Terminal tracker | Desktop application |
| --- | --- | --- |
| Sample interval | 5 seconds | 1 second by default |
| Idle threshold | 180 seconds (3 minutes) | 3 minutes by default |
| Reads `preferences.json` | No | Yes |

To explicitly choose both timing values for the terminal tracker:

```powershell
python track.py --interval 5 --idle-after 180
```

Stop the terminal tracker with `Ctrl+C`. Do not run two trackers against
the same database at the same time.

For a short bounded recording, pass `--duration` with a number of seconds.
The tracker stops by itself at that point; omitting the option keeps the
default of running until `Ctrl+C`:

```powershell
python track.py --duration 300
```


Generate reports:

```powershell
python report.py
python report.py --date 2026-07-20
python report.py --from 2026-07-14 --to 2026-07-20
python report.py --version
```

Explicit `--database`, `--config` and `--output` paths support the `~` home-directory
shortcut, including when it is quoted and the shell leaves it unexpanded:

```powershell
python report.py --database "~/Time Tracker/activity.db" --config "~/Time Tracker/config.json" --output "~/Time Tracker/report.html"
```

The command expands `~` itself. It does not expand environment variables such as
`$HOME` or `%USERPROFILE%`; any expansion performed by your shell happens before
the command receives the argument. Ordinary relative/absolute paths and default
locations remain unchanged.

Reports contain active and idle totals, categories, a timeline overview,
application shares, window titles, and every recorded period. They contain no
external scripts, fonts, trackers, or network dependencies.

## Test the application

Run the automated test suite:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
```

A fictional database for interface checks is described in
[docs/SYNTHETIC_ACTIVITY.md](docs/SYNTHETIC_ACTIVITY.md).

Recommended interface smoke test:

1. start `windows_app.py` and confirm the status is **Running**;
2. switch between several applications and verify the live title updates;
3. open **Usage analysis** and confirm applications and tabs appear;
4. stop and restart tracking;
5. generate and open today's HTML report;
6. test **Reset** only with disposable data.

## Build and release

Build the Windows application:

```powershell
.\build_windows.ps1
```

Build a tested installer:

```powershell
.\build_release.ps1 -Version 1.3.0
```

This produces the installer, portable ZIP and both checksums under `release\`. Pull requests and
changes to `main` run `.github/workflows/tests.yml` on Windows Python 3.11,
Windows Python 3.13, and Ubuntu Python 3.12. The Ubuntu job runs the existing
core tests only. Sampling, the desktop window, and the installed tracker remain
Windows-only. Pushing a semantic version
tag such as `v1.3.0` starts `.github/workflows/release.yml`, which tests the
project, builds the installer and portable ZIP, and publishes the GitHub release.

Never reuse or move a published version tag. If a released version changes,
increment the version and create a new tag.

## Project structure

```text
.
├── windows_app.py                 # Windows desktop interface
├── track.py                       # command-line tracking
├── report.py                      # command-line report generation
├── timetracker\                   # tracking, storage, and analytics
├── tests\                         # automated tests
├── assets\                        # repository and report visuals
├── packaging\installer.iss       # Inno Setup definition
├── build_windows.ps1              # PyInstaller build
└── build_release.ps1              # tested installer build
```

## Known limitations

- foreground focus is measured, not the mouse pointer position;
- activity shorter than the sampling interval may not be observed;
- some elevated windows may hide their title from a non-elevated application;
- browser-tab reporting depends on the title format provided by the browser;
- the application currently supports Windows only.

## Contributing

Bug reports, feature ideas, documentation improvements, and code contributions
are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) for the fork-first setup,
then the [architecture guide](docs/ARCHITECTURE.md), and browse the
[roadmap](ROADMAP.md), or start with a
[`good first issue`](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).

Choose an [open, unassigned starter task](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22good%20first%20issue%22) or browse the wider [help wanted backlog](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22help%20wanted%22). Each issue includes starting files, acceptance criteria and validation guidance.
Comment with a short plan before starting and work on one claimed issue.

### Choose your first contribution

You do not need to tackle a large feature. Start with one focused task that
matches your skills:

| Your interests | Starting point | Environment |
| --- | --- | --- |
| Writing and onboarding | [Open documentation tasks](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3Adocumentation%20label%3A%22good%20first%20issue%22) | Read and preview Markdown; verify any documented commands on their target platform |
| Python and unit tests | [Find Python and testing tasks](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22good%20first%20issue%22%20Python) | Python core; Windows or a configured non-Windows development environment |
| HTML and accessibility | [Find accessibility tasks](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20accessibility) | Python to generate fictional reports; browser and accessibility checks |
| GitHub Actions | [Find GitHub Actions tasks](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20%22GitHub%20Actions%22) | Workflow YAML and CI run evidence |
| Windows testing | [Find Windows testing tasks](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20Windows) | A real Windows desktop with disposable data |

Issue links are examples, not reservations. Issue availability can change,
so check the current assignee, comments and linked pull requests before
choosing one. The [live starter list](https://github.com/HafidIdrissi/Time-Tracker/issues?q=is%3Aissue%20is%3Aopen%20no%3Aassignee%20label%3A%22good%20first%20issue%22)
filters for open, unassigned issues; a maintainer may also have confirmed a
claim in the discussion.

Read [CONTRIBUTING.md](CONTRIBUTING.md), comment with your approach and wait for
scope confirmation. For a code change, run focused tests and the full suite;
for documentation, report the walkthrough you actually performed. The
[architecture guide](docs/ARCHITECTURE.md) and
[fictional data guide](docs/SYNTHETIC_ACTIVITY.md) help you explore safely.

For usage questions, see [SUPPORT.md](SUPPORT.md). Please follow the
[Code of Conduct](CODE_OF_CONDUCT.md) in all project spaces.

## License and publisher

Local Time Tracker is published by **H.I. SOLUTIONS** and licensed under the
[MIT License](LICENSE). Legal publisher information is available in
[LEGAL.md](LEGAL.md).
