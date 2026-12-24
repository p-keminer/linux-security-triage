import logging
import os
from pathlib import Path

from linux_security_triage.datastructures.enums import ConfigStatus
from linux_security_triage.datastructures.models import ConfigResult

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib


class Config:
    def __init__(self, timestamp: str) -> None:
        self.timestamp = timestamp
        self.config_path = Path(__file__).resolve().parent / "config.toml"
        self.logger = logging.getLogger(__name__)
        self.dirs: dict[str, object]
        self.result = ConfigResult()
        self.allowed_dir_names = [
            "reports",
            "logs",
            "baselines",
            "history",
            "analysis",
        ]
        self.required_dirs = [
            "reports",
            "logs",
        ]

    def create_log_dir_and_file(self, log_path: Path) -> Path | None:
        filename = log_path / f"log_{self.timestamp}.log"
        try:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            log_path.mkdir(mode=0o700, exist_ok=True, parents=True)
            log_file = os.open(filename, flags, 0o600)
            os.close(log_file)
        except OSError as e:
            self.logger.debug(
                f"ERROR: {e}Could not create {filename}, returned"
            )
            self.result.statuses.append(ConfigStatus.UNAVAILABLE)
            return None
        self.result.statuses.append(ConfigStatus.SUCCESS)
        return filename

    def config_logs(self, log_path: Path) -> None:

        if (filename := self.create_log_dir_and_file(log_path)) is not None:
            try:
                handler = logging.FileHandler(filename, encoding="utf-8")
                logging.basicConfig(
                    level=logging.DEBUG,
                    format="%(levelname)s | %(name)s | %(message)s",
                    handlers=[handler],
                    force=True,
                )
            except OSError as creation_error:
                self.logger.debug(
                    f"ERROR: {creation_error}"
                    f"Could not config logging, returned"
                    "Attempting cleanup if file was created..."
                )
                self.result.statuses.append(ConfigStatus.UNAVAILABLE)
                try:
                    filename.unlink(missing_ok=True)
                except OSError as cleanup_error:
                    self.logger.debug(
                        f"Error: {cleanup_error}\n"
                        f"Created {filename} but couldn't delete, continued"
                    )
                    self.result.statuses.append(ConfigStatus.FAILED)
            else:
                self.result.statuses.append(ConfigStatus.SUCCESS)

    def load_config(self) -> bool:
        try:
            with self.config_path.open("rb") as file:
                self.dirs = tomllib.load(file)
        except FileNotFoundError as e:
            self.logger.debug(
                f"ERROR: {e}Could not find config.toml, returned"
            )
            self.result.statuses.append(ConfigStatus.UNAVAILABLE)
            return False
        except PermissionError as e:
            self.logger.debug(
                f"ERROR: {e}Could not read config.toml, returned"
            )
            self.result.statuses.append(ConfigStatus.DENIED)
            return False
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
            self.logger.debug(
                f"ERROR: {e}Invalid TOML Syntax in config.toml, returned"
            )
            self.result.statuses.append(ConfigStatus.INVALID)
            return False
        except OSError as e:
            self.logger.debug(f"ERROR: {e}returned")
            self.result.statuses.append(ConfigStatus.FAILED)
            return False
        self.result.statuses.append(ConfigStatus.SUCCESS)
        return True

    def check_required_dirs(self) -> set:
        self.result.missing = (
            set(self.required_dirs) - self.result.paths.keys()
        )
        return set(self.required_dirs) - self.result.paths.keys()

    def validate_config(self) -> None:

        if (paths := self.dirs.get("paths", None)) is None:
            self.logger.debug("Attribute [paths] not found, returned")
            self.result.statuses.append(ConfigStatus.INVALID)
            return

        if not isinstance(paths, dict):
            self.logger.debug(
                f"Invalid datatype got {type(paths)} instead dict, returned"
            )
            self.result.statuses.append(ConfigStatus.INVALID)
            return

        for name, datatype in paths.items():
            if not isinstance(datatype, str):
                self.logger.debug(
                    f"Invalid datatype got {type(datatype)} instead str, continued"
                )
                self.result.statuses.append(ConfigStatus.INVALID)
                continue

            if name not in self.allowed_dir_names:
                self.logger.debug(
                    f"Invalid directory name: {name} allowed: {self.allowed_dir_names}, continued"
                )
                self.result.statuses.append(ConfigStatus.INVALID)
                continue

            try:
                dir_path = Path(datatype).expanduser()
            except RuntimeError as e:
                self.logger.debug(
                    f"Error: {e}\nInvalid User name, continued"
                )
                self.result.statuses.append(ConfigStatus.INVALID)
                continue

            if not dir_path.is_absolute():
                self.logger.debug(
                    f"Expected absolute Path, got {dir_path} instead, continued"
                )
                self.result.statuses.append(ConfigStatus.INVALID)
                continue

            self.result.paths[name] = dir_path

        if self.check_required_dirs():
            self.logger.debug(
                f"Expected {self.required_dirs} in config.toml.\n"
                f"Missing: {', '.join(sorted(self.result.missing))},"
                f" continued"
            )
            self.result.statuses.append(ConfigStatus.INVALID)
            return

        self.result.statuses.append(ConfigStatus.SUCCESS)

    def config(self) -> ConfigResult:
        if self.load_config():
            self.validate_config()
        return self.result
