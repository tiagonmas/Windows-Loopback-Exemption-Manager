"""Build and validate a single executable with a Windows UAC manifest."""

import hashlib
import subprocess
import sys
import sysconfig
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def version_file(name: str) -> Path:
    """Use the package version in Windows Explorer and in the EXE properties."""
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"][
        "version"
    ]
    numbers = (*map(int, version.split(".")), 0)
    path = ROOT / "build" / f"{name}.version.txt"
    path.parent.mkdir(exist_ok=True)
    path.write_text(
        f"""VSVersionInfo(
    ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}),
    kids=[
        StringFileInfo([StringTable('040904B0', [
            StringStruct('ProductName', 'Loopback Next'),
            StringStruct('FileDescription', 'Loopback Next · AppContainer Exemptions'),
            StringStruct('OriginalFilename', '{name}.exe'),
            StringStruct('ProductVersion', '{version}'),
            StringStruct('FileVersion', '{version}')
        ]), StringTable('080404B0', [
            StringStruct('ProductName', 'Loopback Next'),
            StringStruct('FileDescription', 'Loopback Next · 环回豁免管理器'),
            StringStruct('OriginalFilename', '{name}.exe'),
            StringStruct('ProductVersion', '{version}'),
            StringStruct('FileVersion', '{version}')
        ])]),
        VarFileInfo([VarStruct('Translation', [1033, 1200, 2052, 1200])])
    ]
)""",
        encoding="utf-8",
    )
    return path


def verify_executable(path: Path) -> None:
    from PyInstaller.archive.readers import CArchiveReader
    from PyInstaller.utils.win32.winmanifest import read_manifest_from_executable

    manifest = ET.fromstring(read_manifest_from_executable(str(path)))
    level = manifest.find(".//{*}requestedExecutionLevel")
    if (
        level is None
        or level.get("level") != "requireAdministrator"
        or level.get("uiAccess") != "false"
    ):
        raise SystemExit("EXE 的管理员权限清单不符合预期。")
    archive = CArchiveReader(str(path))
    if archive.extract("LICENSE") != (ROOT / "LICENSE").read_bytes():
        raise SystemExit("Embedded MS-PL license does not match LICENSE.")
    if not any(
        name.lower().endswith("python3" + str(sys.version_info.minor) + ".dll")
        for name in archive.toc
    ):
        raise SystemExit("未在单文件中找到 Python 运行库。")
    if "_tkinter.pyd" not in archive.toc:
        raise SystemExit("未在单文件中找到 Tkinter。")


def main():
    if sys.platform != "win32":
        raise SystemExit("请在 Windows 上打包。")
    arch = sysconfig.get_platform().removeprefix("win-").replace("amd64", "x64")
    name = f"LoopbackNext-{arch}"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--windowed",
            "--onefile",
            "--uac-admin",
            "--add-data",
            f"{ROOT / 'LICENSE'}:.",
            "--noupx",
            # Avoid unpacking an elevated process in a shared user temp directory.
            "--runtime-tmpdir",
            "%ProgramFiles%",
            "--name",
            name,
            "--specpath",
            "build",
            "--icon",
            str(ROOT / "Loopback" / "Windows2.ico"),
            "--version-file",
            str(version_file(name)),
            "LoopbackNext.pyw",
        ],
        cwd=ROOT,
        check=True,
    )
    exe = DIST / f"{name}.exe"
    verify_executable(exe)
    with exe.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    exe.with_suffix(".exe.sha256").write_text(f"{digest}  {exe.name}\n", encoding="ascii")
    print(f"{exe}\nSHA-256  {digest}")


if __name__ == "__main__":
    main()
