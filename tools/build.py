"""Build and validate a single executable with a Windows UAC manifest."""

import hashlib
import subprocess
import sys
import sysconfig
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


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
    name = f"LoopbackManager-{arch}"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--windowed",
            "--onefile",
            "--uac-admin",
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
            "LoopbackManager.pyw",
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
