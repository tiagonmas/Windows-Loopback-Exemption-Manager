# Loopback Next

English · [简体中文](README.zh-CN.md)

**[Download for Windows x64](https://github.com/Alano-ai/Loopback-Next/releases/latest/download/LoopbackNext-x64.exe)** · [Release notes and SHA-256](https://github.com/Alano-ai/Loopback-Next/releases/latest) · [MS-PL](LICENSE)

Loopback Next manages Windows AppContainer loopback exemptions. If a UWP app cannot reach a development server or proxy on the same PC because of network isolation, you can allow that app to connect to local services. The tool leaves your system proxy and inbound ports unchanged.

The single EXE runs without a separate Python installation. It follows the Windows display language and light or dark mode. You can review all pending changes before saving. Loopback Next backs up the current exemptions and reads them back after writing to verify the result.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/manager-en-dark.png">
  <img src="docs/manager-en.png" alt="Loopback Next with sample apps and one pending exemption for Code Editor">
</picture>

[Light theme](docs/manager-en.png) · [Dark theme](docs/manager-en-dark.png)

## Get started

1. Download `LoopbackNext-x64.exe` from the [latest release](https://github.com/Alano-ai/Loopback-Next/releases/latest). The executable is unsigned. Compare the output of `Get-FileHash .\LoopbackNext-x64.exe -Algorithm SHA256` with the published checksum before running it.
2. Double-click the EXE and approve the Windows administrator prompt. If you cancel, the app exits. Opening the app and refreshing the list do not change any exemptions.
3. Find the target app, click its **Exempt** cell, then choose **Save changes**. Review the list before confirming. Remove the exemption when you finish debugging.

**Upgrading from 2.0.x** — Close the previous version and run the new EXE. Your Windows exemptions and existing backups stay in place.

## Language and appearance

Loopback Next uses Simplified Chinese for Chinese Windows display languages and English for all others. It checks the current user's display language independently of the region and keyboard settings. When Windows reports a change, the app updates its labels without losing your search, selection or pending edits. An open confirmation dialog keeps its language until you close it.

Windows supplies installed app names, system error messages and the administrator prompt. Their language can differ from the interface.

## Manage exemptions

| Action | How |
| --- | --- |
| Find an app | Press `Ctrl+F` and type a name, package family name or security identifier (SID). Select a row to copy its SID from the bottom field. |
| Toggle an exemption | Click the **Exempt** cell or press `Space` on a selected row. Toggle again to undo. Amber rows have pending changes. |
| Filter the list | **Checked only** includes pending selections. Unchecking an app hides it until you clear the filter. |
| Review and save | Press `Ctrl+S`. The review includes changes hidden by filters. |
| Reload from Windows | Press `F5`. Refreshing or exiting prompts you before discarding edits. |

An **Unmatched app** is a SID in the Windows exemption list with no matching entry in the current AppContainer list. It may still be in use. It stays exempt unless you explicitly uncheck it and confirm the change.

## Verify and recover

Run `CheckNetIsolation.exe LoopbackExempt -s` in an administrator terminal to check the system list independently. If an app is missing, launch it once and refresh. Ordinary desktop apps may not have an AppContainer.

Before saving, Loopback Next merges your edits with the current system list. If the list changes during backup, it stops before writing. If verification fails, check the system list before retrying. Avoid running multiple exemption managers at once.

Backups are JSON files in `%LOCALAPPDATA%\LoopbackManager\Backups`, named by UTC time. Compare the SID keys in `exemptions` with the current list and undo only the changes you intended to reverse. Keep these files private.

## Run from source

Use CPython 3.11 or later with Tcl/Tk on Windows. The app uses the standard library and calls Windows Network Isolation APIs directly. Open `LoopbackNext.pyw` or run the following commands from the project root.

```powershell
python -m loopback_manager
python -m loopback_manager --check
python -m unittest discover -v
```

The source `--check` command runs a read-only check without requesting elevation. Run it in an administrator terminal to see the totals. Exit codes are `0` for success, `5` for access denied and `1` for other startup or read errors. The packaged EXE always requests elevation and reports only the exit code.

To build a single EXE, install `requirements-build.txt` in a virtual environment and run `python tools/build.py`. Build and test details are in [CONTRIBUTING.md](CONTRIBUTING.md) (Chinese).

## Windows 11 compatibility

The project targets Windows 11 through [version 26H2](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information). The source and x64 executable passed read-only checks on Windows 11 24H2 build 26100.9725 with Python 3.14.11 and Tk 9.0.4. Automated tests use simulated settings for writes and simulate display language changes. Versions 25H2, 26H1 and 26H2 have not been tested on physical devices.

## License and credits

Loopback Next is licensed under the [Microsoft Public License (MS-PL)](LICENSE), following the [original CodePlex license](https://codeplexarchive.org/projecttab/license/loopback/). Keep the original notices and include the full license when distributing source. Binary distribution terms must comply with MS-PL. Third-party components retain their own licenses.

This Python rewrite builds on [Windows Loopback Exemption Manager](https://github.com/tiagonmas/Windows-Loopback-Exemption-Manager) by Tiago Andrade e Silva, migrated from CodePlex in 2017. Thanks to [Eric Lawrence](https://stackoverflow.com/users/126229/ericlaw) for help with the original native API calls. The [C# / WPF project](Loopback/) and [original screenshot](loopbackSampleExecution.png) remain available for reference. The executable uses the original icon.
