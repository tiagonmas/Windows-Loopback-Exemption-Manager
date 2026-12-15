"""Manage pending changes separately from the Windows configuration."""

import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from .i18n import tr


@dataclass(frozen=True)
class App:
    sid: str
    name: str
    family: str


# Keep the original SID_AND_ATTRIBUTES flags of existing entries.
Config = dict[str, int]


class Backend(Protocol):
    def applications(self) -> list[App]: ...
    def read(self) -> Config: ...
    def write(self, config: Config) -> None: ...


def backup(config: Config, directory: Path | None = None) -> Path:
    if directory is None:
        directory = Path(os.environ["LOCALAPPDATA"]) / "LoopbackManager" / "Backups"
    directory.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC)
    path = directory / f"{now:%Y%m%dT%H%M%S.%fZ}.json"
    data = {"created_utc": now.isoformat(), "exemptions": config}
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.flush()
        os.fsync(stream.fileno())
    return path


class Manager:
    def __init__(self, backend: Backend, backup_dir: Path | None = None):
        self.backend = backend
        self.backup_dir = backup_dir
        self.installed: dict[str, App] = {}
        self.config: Config = {}
        self.changes: dict[str, bool] = {}

    def refresh(self) -> None:
        # Publish the snapshot only after both operations succeed.
        apps = sorted(self.backend.applications(), key=lambda app: app.name.casefold())
        config = self.backend.read()
        self.installed = {app.sid: app for app in apps}
        self.config = config
        self.changes.clear()

    def enabled(self, sid: str) -> bool:
        return self.changes.get(sid, sid in self.config)

    def apps(self) -> list[App]:
        unmatched = [
            App(sid, tr("unmatched"), sid) for sid in self.config if sid not in self.installed
        ]
        return [*self.installed.values(), *unmatched]

    def toggle(self, sid: str) -> None:
        if sid not in self.installed and sid not in self.config:
            raise ValueError(tr("unknown"))
        if sid in self.changes:
            del self.changes[sid]
        else:
            self.changes[sid] = sid not in self.config

    def filtered(self, query: str = "", enabled_only: bool = False) -> list[App]:
        term = query.strip().casefold()
        return [
            app
            for app in self.apps()
            if (not enabled_only or self.enabled(app.sid))
            and any(term in text.casefold() for text in (app.name, app.family, app.sid))
        ]

    def save(self) -> Path | None:
        if not self.changes:
            return None
        current = self.backend.read()
        target = current.copy()
        for sid, enabled in self.changes.items():
            if enabled:
                target.setdefault(sid, 0)
            else:
                target.pop(sid, None)

        path = None
        if target != current:
            path = backup(current, self.backup_dir)
            if self.backend.read() != current:
                raise RuntimeError(tr("conflict"))
            self.backend.write(target)
            actual = self.backend.read()
            if actual != target:
                raise RuntimeError(tr("mismatch", path=path))
        self.config = target
        self.changes.clear()
        return path
