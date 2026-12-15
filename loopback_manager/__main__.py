import argparse
import sys
from pathlib import Path

if __name__ == "__main__" and not __package__:
    # ShellExecuteW starts this exact script in isolated mode after UAC.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def main() -> int:
    from loopback_manager.i18n import tr

    parser = argparse.ArgumentParser(description=tr("title"))
    parser.add_argument("--check", action="store_true", help=tr("check_help"))
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error(tr("windows_required"))

    try:
        from loopback_manager.windows import is_admin, restart_as_admin

        if not args.check and not is_admin():
            if getattr(sys, "frozen", False):
                raise PermissionError(tr("admin_required"))
            try:
                restart_as_admin()
            except OSError as exc:
                if exc.winerror == 1223:  # ERROR_CANCELLED
                    return 0
                raise
            return 0

        from loopback_manager.gui import run

        return run(args.check)
    except (ImportError, OSError, ValueError, RuntimeError, AttributeError) as exc:
        detail = str(exc)
        if isinstance(exc, ImportError):
            detail += "\n" + tr("tk_missing")
        if args.check:
            if sys.stderr:
                print(detail, file=sys.stderr)
        else:
            from ctypes import windll

            windll.user32.MessageBoxW(None, detail, tr("title"), 0x10)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
