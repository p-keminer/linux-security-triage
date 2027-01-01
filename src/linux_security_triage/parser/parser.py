import json
import logging
import math
import re
import shlex
from typing import Any, Callable

from linux_security_triage.datastructures.bytes import DECODING_ERROR
from linux_security_triage.datastructures.commands import DNF_UPDATES_AVAILABLE
from linux_security_triage.datastructures.dictionaries import (
    get_parsing_methods,
)
from linux_security_triage.datastructures.enums import (
    Categories,
    PackagesKey,
    ReportField,
)
from linux_security_triage.datastructures.models import (
    CollectionResult,
    CommandResult,
    CommandStatus,
    ParsedReportResult,
    ParsingResult,
    ParsingStatus,
    ReportResult,
)
from linux_security_triage.helper import parser_helper
from linux_security_triage.helper.parser_helper import (
    erase_inline_comments,
    parse_float,
    parse_socket_endpoint,
    reject_constant,
)


class TriageParser:
    def __init__(self, results: ReportResult | None = None) -> None:
        self.results = results
        self.parsing_methods = get_parsing_methods(self)
        self.logger = logging.getLogger(__name__)
        self.report = ParsedReportResult | None

    def init_report(self) -> None:
        if self.results is None:
            raise ValueError("Results are not initialized")
        self.report = ParsedReportResult(
            metadata=self.results.metadata, timestamp=self.results.timestamp
        )

    def set_result(self, result: ReportResult) -> None:
        self.results = result
        self.init_report()

    def verify_length(
        self, data: list, expected: int, context: str = "Input"
    ) -> bool:
        if len(data) != expected:
            self.logger.debug(
                f"{context}: expected {expected}, got {len(data)}, skipped input"
            )
            return False
        return True

    def decode_utf8(
        self, data: bytes, *, strip_bom: bool = True
    ) -> str | None:
        try:
            string = data.decode("utf-8-sig" if strip_bom else "utf-8")
        except UnicodeDecodeError as e:
            self.logger.debug(f"Invalid UTF-8: {e}, skipped input")
            return None
        return string

    def decode_utf8_lines(self, data: bytes) -> str:
        lines = []
        for index, line in enumerate(data.splitlines()):
            decoded_line = self.decode_utf8(line, strip_bom=index == 0)
            if decoded_line is None:
                lines.append(DECODING_ERROR)
                continue
            lines.append(decoded_line)
        return "\n".join(lines)

    def evaluate_decoding_error(
        self, text: str, *, strip: bool = True
    ) -> ParsingResult:
        lines = [
            line.strip() if strip else line
            for line in text.splitlines()
            if line.strip()
        ]
        return (
            ParsingResult(data=None, status=ParsingStatus.INVALID)
            if lines and all(line == DECODING_ERROR for line in lines)
            else ParsingResult(data=lines, status=ParsingStatus.PARTIAL)
            if any(line == DECODING_ERROR for line in lines)
            else ParsingResult(data=lines, status=ParsingStatus.SUCCESS)
        )

    def parse_lines(self, data: bytes, *, strip: bool = True) -> ParsingResult:
        text = self.decode_utf8_lines(data)
        return self.evaluate_decoding_error(text, strip=strip)

    def get_single_line(self, lines: list[str], context: str) -> str | None:
        readable = [line for line in lines if line != DECODING_ERROR]
        if not self.verify_length(readable, 1, context):
            return None
        return readable[0]

    def parse_text_lines(self, data: bytes) -> ParsingResult:
        lines = self.parse_lines(data)
        if lines.status != ParsingStatus.PARTIAL:
            return lines
        return self.get_parsing_result(
            [line for line in lines.data if line != DECODING_ERROR], True
        )

    def parse_json(
        self, json_input: bytes, context: str = "JSON"
    ) -> ParsingResult:
        if (string := self.decode_utf8(json_input)) is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        try:
            result = json.loads(
                string, parse_constant=reject_constant, parse_float=parse_float
            )
        except (ValueError, RecursionError) as e:
            self.logger.debug(
                f"{context}: parsing failed: {e}, returned INVALID"
            )
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        if isinstance(result, (dict, list)):
            return ParsingResult(data=result, status=ParsingStatus.SUCCESS)

        self.logger.debug(
            f"{context}: expected dict or list, got {type(result).__name__}, returned INVALID"
        )
        return ParsingResult(data=None, status=ParsingStatus.INVALID)

    def parse_boot_history(self, data: bytes) -> ParsingResult:
        if not data:
            return ParsingResult(data=[], status=ParsingStatus.SUCCESS)
        return self.parse_json(data, context="Boot history")

    def get_parsing_result(
        self, data: list | dict, malformed: bool
    ) -> ParsingResult:
        if not malformed:
            return ParsingResult(data=data, status=ParsingStatus.SUCCESS)
        return (
            ParsingResult(data=data, status=ParsingStatus.PARTIAL)
            if data
            else ParsingResult(data=None, status=ParsingStatus.INVALID)
        )

    def parse_records(
        self,
        records: ParsingResult,
        convert: Callable[[Any], dict],
        context: str,
    ) -> ParsingResult:
        if records.data is None:
            return records

        parsed = []
        malformed = records.status == ParsingStatus.PARTIAL
        for index, record in enumerate(records.data, start=1):
            if record == DECODING_ERROR: continue  # fmt: skip
            try:
                parsed.append(convert(record))
            except (ValueError, TypeError, IndexError) as e:
                malformed = True
                self.logger.debug(
                    f"{context} record {index}: invalid format ({e}), continued"
                )
        return self.get_parsing_result(parsed, malformed)

    def parse_ndjson(self, ndjson_input: bytes) -> ParsingResult:
        result = []
        malformed = False
        for index, line in enumerate(ndjson_input.splitlines(), start=1):
            if not line.strip(): continue  # fmt: skip
            parsed = self.parse_json(line, f"NDJSON line {index}")
            if parsed.status != ParsingStatus.SUCCESS:
                malformed = True
                continue
            if isinstance(parsed.data, list):
                self.logger.debug(
                    f"NDJSON line {index}: expected an object, got an array, continued"
                )
                malformed = True
                continue
            result.append(parsed.data)
        return self.get_parsing_result(result, malformed)

    def parse_key_value(self, data: bytes) -> ParsingResult:
        result = {}
        string = self.decode_utf8(data)
        if string is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        malformed = False
        for index, line in enumerate(string.splitlines(), start=1):
            new_line = line.strip()
            if not new_line or new_line.startswith("#"):
                continue
            key, separator, value = new_line.partition("=")
            key = key.strip()
            if not key or not separator:
                malformed = True
                self.logger.debug(
                    f"Invalid key-value assignment on line {index}, continued"
                )
                continue
            result[key] = value.strip()
        return self.get_parsing_result(result, malformed)

    def parse_nul(self, data: bytes, field_count: int) -> ParsingResult:
        if field_count <= 0:
            self.logger.debug(
                f"Expected a positive field count, got {field_count}, returned INVALID"
            )
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        fields = data.split(b"\0")
        malformed = fields.pop() != b""
        if malformed:
            self.logger.debug(
                "Expected terminating NUL, got an unfinished field, skipped incomplete record"
            )

        records = []
        for offset in range(0, len(fields), field_count):
            record = fields[offset : offset + field_count]
            if len(record) != field_count:
                if not malformed:
                    self.logger.debug(
                        f"Expected {field_count} NUL fields, got {len(record)}, skipped incomplete record"
                    )
                malformed = True
                break
            records.append(record)
        return self.get_parsing_result(records, malformed)

    def parse_properties(self, data: bytes) -> ParsingResult:
        def convert_service_properties(record: dict) -> dict:
            for key in ("MainPID", "ExecMainStatus"):
                value = record.get(key, "")
                if value.lstrip("-").isdigit():
                    record[key] = int(value)
            return record

        records = []
        malformed = False
        for block in re.split(rb"\n[ \t]*\n", data.strip()):
            properties = self.parse_key_value(block)
            if properties.status != ParsingStatus.SUCCESS:
                malformed = True
            if properties.data:
                records.append(properties.data)
        result = self.get_parsing_result(records, malformed)
        return self.parse_records(
            result, convert_service_properties, "systemctl show"
        )

    def parse_file_records(
        self, data: bytes, metadata: bool = False
    ) -> ParsingResult:
        def convert_file_fields(fields: list[bytes]) -> dict:
            if metadata:
                path_bytes, mode_bytes, uid, gid, size, modified = fields
                return dict(
                    path=path_bytes.decode(),
                    mode=format(int(mode_bytes, 16) & 0o7777, "04o"),
                    file_type=format(int(mode_bytes, 16) & 0o170000, "06o"),
                    uid=int(uid),
                    gid=int(gid),
                    size_bytes=int(size),
                    modified_timestamp=int(modified),
                )
            kind, mode, owner, group, path = (
                value.decode() for value in fields
            )
            return dict(
                path=path, type=kind, mode=mode, owner=owner, group=group
            )

        records = self.parse_nul(data, 6 if metadata else 5)
        return self.parse_records(
            records, convert_file_fields, "File metadata"
        )

    def parse_dns(self, data: bytes) -> ParsingResult:
        string = self.decode_utf8(data)
        if string is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        malformed = False
        parsed = {}
        nameserver = []
        for raw_line in string.splitlines():
            line = erase_inline_comments(raw_line)
            if not line: continue  # fmt: skip

            fields = line.split()
            if len(fields) < 2:  # noqa: PLR2004
                self.logger.debug(
                    f"Expected at least one argument after {fields[0]} got {len(fields) - 1}, continued"
                )
                malformed = True
                continue
            if fields[0] == "nameserver":
                if len(fields) != 2:  # noqa: PLR2004
                    self.logger.debug(
                        f"Expected one argument after {fields[0]} got {len(fields) - 1}, continued"
                    )
                    malformed = True
                    continue
                nameserver.append(fields[1])
                parsed.update({"nameservers": nameserver})
            else:
                parsed.update({fields[0]: fields[1:]})

        return self.get_parsing_result(parsed, malformed)

    def verify_uptime_load_lines(
        self, lines: list[str]
    ) -> tuple[list[str], list[str]] | None:
        if not self.verify_length(lines, 2, "Uptime/load lines"): return None  # fmt: skip
        first_line, second_line = lines[0].split(), lines[1].split()
        if not self.verify_length(first_line, 2, "/proc/uptime fields"): return None  # fmt: skip
        if not self.verify_length(second_line, 5, "/proc/loadavg fields"): return None  # fmt: skip
        return (first_line, second_line)

    def parse_uptime_load(self, data: bytes) -> ParsingResult:
        string = self.decode_utf8(data)
        if string is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        lines = string.splitlines()
        if not (verified := self.verify_uptime_load_lines(lines)):
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        first_line, second_line = verified
        splitted_tasks = second_line[3].split("/")
        if not self.verify_length(
            splitted_tasks, 2, "/proc/loadavg task counts"
        ):
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        try:
            parsed = {
                "uptime_seconds": float(first_line[0]),
                "idle_seconds": float(first_line[1]),
                "load_1m": float(second_line[0]),
                "load_5m": float(second_line[1]),
                "load_15m": float(second_line[2]),
                "running_tasks": int(splitted_tasks[0]),
                "total_tasks": int(splitted_tasks[1]),
                "last_pid": int(second_line[4]),
            }
        except ValueError as e:
            self.logger.debug(
                f"Invalid uptime or load value: {e}, returned INVALID"
            )
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        if not all(
            math.isfinite(value)
            for value in parsed.values()
            if isinstance(value, float)
        ):
            self.logger.debug(
                "Non-finite uptime or load value, returned INVALID"
            )
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        return ParsingResult(data=parsed, status=ParsingStatus.SUCCESS)

    def parse_os_release(self, data: bytes) -> ParsingResult:
        values = self.parse_key_value(data)
        if values.data is None:
            return values

        parsed = {}
        malformed = values.status == ParsingStatus.PARTIAL
        for key, value in values.data.items():
            if match := re.fullmatch(r"'([^']*)'", value):
                parsed[key] = match[1]
            elif match := re.fullmatch(r'"((?:[^"\\]|\\.)*)"', value):
                parsed[key] = re.sub(r'\\(["\\$`])', r"\1", match[1])
            elif re.fullmatch(r"""(?:[^\s"'\\;&|<>()]|\\.)*""", value):
                parsed[key] = re.sub(r"\\(.)", r"\1", value)
            else:
                malformed = True
                self.logger.debug(
                    f"Invalid os-release value for {key}, continued"
                )
        return self.get_parsing_result(parsed, malformed)

    def parse_memory(self, data: bytes) -> ParsingResult:
        string = self.decode_utf8(data)
        if string is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        lines = [line for line in string.splitlines() if line.strip()]
        if not lines:
            return ParsingResult(data={}, status=ParsingStatus.SUCCESS)

        heading, *rows = lines
        columns = heading.split()
        if "total" not in columns or len(set(columns)) != len(columns):
            self.logger.debug(
                "Expected unique free columns including total, got an invalid header, returned INVALID"
            )
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        swap_columns = [
            column for column in columns if column in ("total", "used", "free")
        ]
        row_names = {"Mem:": "memory", "Swap:": "swap"}
        malformed = False
        parsed = {}
        for line in rows:
            label, *values = line.split()
            if label not in row_names:
                self.logger.debug(f"Unexpected free row {label}, continued")
                malformed = True
                continue

            row_columns = columns if label == "Mem:" else swap_columns
            if not self.verify_length(
                values,
                len(row_columns),
                f"free fields in {label.removesuffix(':')} row",
            ):
                malformed = True
                continue

            try:
                row = {
                    column: int(value)
                    for column, value in zip(row_columns, values, strict=True)
                    if value.lower() not in ("-", "n/a")
                }
            except ValueError:
                self.logger.debug(
                    f"Invalid numeric value in free row {label}, continued"
                )
                malformed = True
                continue

            if any(value < 0 for value in row.values()):
                self.logger.debug(
                    f"Negative byte count in free row {label}, continued"
                )
                malformed = True
                continue

            parsed[row_names[label]] = row

        return self.get_parsing_result(parsed, malformed)

    def parse_disk_usage(self, data: bytes) -> ParsingResult:
        string = self.decode_utf8(data)
        if string is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        lines = [line for line in string.splitlines() if line.strip()]
        if not lines:
            return ParsingResult(data=[], status=ParsingStatus.SUCCESS)

        heading, *rows = lines
        header_fields = heading.split(maxsplit=4)
        if not self.verify_length(header_fields, 5, "df header fields"):
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        if "%" not in heading or re.fullmatch(
            r"[+-]?[0-9]+|-", header_fields[0]
        ):
            self.logger.debug("Missing or invalid df header, returned INVALID")
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        columns = ("size", "used", "available", "usage_percent")
        malformed = False
        parsed = []
        for line in rows:
            fields = line.split(maxsplit=4)
            if not self.verify_length(fields, 5, "df row fields"):
                malformed = True
                continue

            size, used, available, percent, mountpoint = fields
            if percent.lower() not in ("-", "n/a") and not re.fullmatch(
                r"-?[0-9]+%", percent
            ):
                self.logger.debug(
                    f"Expected a percentage in df row, got {percent!r}, continued"
                )
                malformed = True
                continue

            try:
                row: dict[str, int | str] = {
                    column: int(value)
                    for column, value in zip(
                        columns,
                        (size, used, available, percent.removesuffix("%")),
                        strict=True,
                    )
                    if value.lower() not in ("-", "n/a")
                }
            except ValueError:
                self.logger.debug("Invalid numeric value in df row, continued")
                malformed = True
                continue

            if mountpoint != "-":
                row["mountpoint"] = mountpoint
            parsed.append(row)

        return self.get_parsing_result(parsed, malformed)

    def parse_kernel(self, data: bytes) -> ParsingResult:
        string = self.decode_utf8(data)
        if string is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        fields = string.split()
        if not self.verify_length(fields, 3, "uname -srm fields"):
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        name, release, architecture = fields
        kernel = {
            "name": name,
            "release": release,
            "architecture": architecture,
        }
        return ParsingResult(data=kernel, status=ParsingStatus.SUCCESS)

    def parse_kernel_modules(self, data: bytes) -> ParsingResult:
        def convert_kernel_module(line: str) -> dict:
            name, size, count, *rest = line.split(maxsplit=3)
            return dict(
                name=name,
                size_bytes=int(size),
                reference_count=int(count),
                used_by=rest[0].split(",") if rest else [],
            )

        lines = self.parse_lines(data)
        if lines.data and lines.data[0].startswith("Module "):
            lines.data = lines.data[1:]
        return self.parse_records(lines, convert_kernel_module, "lsmod")

    def parse_file_capabilities(self, data: bytes) -> ParsingResult:
        def convert_file_capabilities(line: str) -> dict:
            path, capabilities = line.rsplit(" ", 1)
            if "[rootid=" in capabilities:
                path, root = line.rsplit(" [rootid=", 1)
                path, capabilities = path.rsplit(" ", 1)
                return dict(
                    path=path,
                    capabilities=capabilities,
                    root_id=int(root.rstrip("]")),
                )
            return dict(path=path, capabilities=capabilities)

        return self.parse_records(
            self.parse_lines(data), convert_file_capabilities, "getcap"
        )

    def parse_file_acls(self, data: bytes) -> ParsingResult:
        def convert_file_acl(block: str) -> dict:
            header = {}
            entries = []
            for line in block.splitlines():
                if line.startswith("# "):
                    key, sep, value = line[2:].partition(":")
                    if sep:
                        header[key] = value.strip()
                elif line:
                    entry, _, annotation = line.partition("#")
                    kind, qualifier, permissions = entry.strip().rsplit(":", 2)
                    acl_entry = dict(
                        kind=kind, qualifier=qualifier, permissions=permissions
                    )
                    if annotation.strip().startswith("effective:"):
                        acl_entry["effective"] = annotation.strip().partition(
                            ":"
                        )[2]
                    entries.append(acl_entry)
            if "file" not in header:
                raise ValueError("missing file header")
            return {"path": header.pop("file"), **header, "entries": entries}

        text = self.decode_utf8(data)
        if text is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        blocks = re.split(r"\n[ \t]*\n", text.strip()) if text.strip() else []
        records = ParsingResult(data=blocks, status=ParsingStatus.SUCCESS)
        return self.parse_records(records, convert_file_acl, "getfacl")

    def parse_sshd_config(self, data: bytes) -> ParsingResult:
        lines = self.parse_lines(data)
        if lines.data is None:
            return lines

        malformed = lines.status == ParsingStatus.PARTIAL
        values: dict[str, list[str]] = {}
        for line in lines.data:
            if line == DECODING_ERROR: continue  # fmt: skip
            key, _, value = line.partition(" ")
            if not value:
                malformed = True
                self.logger.debug(
                    "sshd: expected directive and value, got a missing value, continued"
                )
                continue
            values.setdefault(key, []).append(value.strip())
        return self.get_parsing_result(values, malformed)

    def parse_kernel_settings(self, data: bytes) -> ParsingResult:
        settings = self.parse_key_value(data)
        if settings.data is None:
            return settings
        parsed = {
            key: int(value) if value.removeprefix("-").isdecimal() else value
            for key, value in settings.data.items()
        }
        return ParsingResult(data=parsed, status=settings.status)

    def parse_selinux_mode(self, data: bytes) -> ParsingResult:
        lines = self.parse_lines(data)
        if lines.data is None:
            return lines
        mode = self.get_single_line(lines.data, "getenforce lines")
        if mode is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        if mode not in ("Enforcing", "Permissive", "Disabled"):
            self.logger.debug(
                f"getenforce: expected SELinux mode, got {mode!r}, returned INVALID"
            )
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        return ParsingResult(data={"mode": mode.lower()}, status=lines.status)

    def parse_firewalld_state(self, data: bytes) -> ParsingResult:
        lines = self.parse_lines(data)
        if lines.data is None:
            return lines
        state = self.get_single_line(lines.data, "firewall-cmd state")
        if state is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        if state not in ("running", "not running"):
            self.logger.debug(
                "firewall-cmd: expected running or not running, returned INVALID"
            )
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        return ParsingResult(data={"state": state}, status=lines.status)

    def parse_sudo_group(self, data: bytes) -> ParsingResult:
        def convert_sudo_group(line: str) -> dict:
            name, _, gid, members = line.split(":")
            return dict(
                name=name,
                gid=int(gid),
                members=members.split(",") if members else [],
            )

        return self.parse_records(
            self.parse_lines(data), convert_sudo_group, "getent group"
        )

    def parse_ufw_status(self, data: bytes) -> ParsingResult:
        lines = self.parse_lines(data)
        if lines.data is None:
            return lines

        malformed = lines.status == ParsingStatus.PARTIAL
        settings: dict[str, str] = {}
        rules: list[dict[str, str]] = []
        for line in lines.data:
            if line == DECODING_ERROR: continue  # fmt: skip
            if re.fullmatch(r"[- ]+", line) or re.match(r"To\s{2,}Action\s{2,}From", line): continue  # fmt: skip
            fields = re.split(r"\s{2,}", line, maxsplit=2)
            if len(fields) == 3:  # noqa: PLR2004
                destination, action, source = fields
                rules.append(
                    dict(destination=destination, action=action, source=source)
                )
            elif match := re.fullmatch(r"([^:]+):\s+(.+)", line):
                settings[match[1].lower().replace(" ", "_")] = match[2]
            else:
                malformed = True
                self.logger.debug(
                    "ufw: expected a setting or rule, got an unrecognized line, continued"
                )
        result = {"settings": settings, "rules": rules}
        if malformed and not any(result.values()):
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        return self.get_parsing_result(result, malformed)

    def parse_fail2ban_status(self, data: bytes) -> ParsingResult:
        settings = self.parse_key_value(
            b"\n".join(
                line.lstrip(b"| -\x60\t").replace(b":", b"=", 1)
                for line in data.splitlines()
                if b":" in line
            )
        )
        if settings.data is None:
            return settings
        result: dict[str, int | list[str]] = {}
        malformed = settings.status == ParsingStatus.PARTIAL
        count = settings.data.get("Number of jail")
        if count is not None and count.isdecimal():
            result["jail_count"] = int(count)
        else:
            malformed = True
            self.logger.debug(
                f"fail2ban-client: expected a numeric jail count, got {count!r}"
            )

        jails = settings.data.get("Jail list")
        if jails is None:
            malformed = True
            self.logger.debug("fail2ban-client: missing Jail list")
        else:
            result["jails"] = [
                name.strip() for name in jails.split(",") if name.strip()
            ]
        return self.get_parsing_result(result, malformed)

    def parse_identity(self, data: bytes) -> ParsingResult:
        lines = self.parse_lines(data)
        if lines.data is None:
            return lines
        line = self.get_single_line(lines.data, "id lines")
        if line is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        result = {}
        for key, value in re.findall(
            r"(\w+)=((?:[0-9]+(?:\([^)]*\))?,?)+)", line
        ):
            entries = []
            for number, name in re.findall(r"([0-9]+)(?:\(([^)]*)\))?", value):
                entries.append(
                    {"id": int(number), **({"name": name} if name else {})}
                )
            result[key] = entries if key == "groups" else entries[0]
        if not result:
            self.logger.debug(
                "id: expected numeric IDs, found no matching fields, returned INVALID"
            )
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        return ParsingResult(data=result, status=lines.status)

    def parse_account_database(
        self, data: bytes, group: bool = False
    ) -> ParsingResult:
        def convert_account_entry(line: str) -> dict:
            fields = line.split(":")
            if group:
                name, _, gid, members = fields
                return dict(
                    name=name,
                    gid=int(gid),
                    members=members.split(",") if members else [],
                )
            name, _, uid, gid, description, home, shell = fields
            return dict(
                name=name,
                uid=int(uid),
                gid=int(gid),
                description=description,
                home=home,
                shell=shell,
            )

        return self.parse_records(
            self.parse_lines(data), convert_account_entry, "getent"
        )

    def parse_login_history(self, data: bytes) -> ParsingResult:
        def convert_login_event(line: str) -> dict:
            stamp = r"\d{4}-\d\d-\d\dT\S+"
            match = re.fullmatch(
                rf"(\S+)\s+(.*?)\s+({stamp})(?:\s+-\s+({stamp}))?(?:\s+(.*))?",
                line,
            )
            if match is None:
                raise ValueError("unexpected login format")
            user, origin, start, end, status = match.groups()
            record = dict(user=user, login_at=start)
            if origin:
                terminal = re.match(r"system (?:boot|down)(?:\s+|$)", origin)
                if terminal:
                    record["terminal"] = terminal[0].strip()
                    source = origin[terminal.end() :]
                else:
                    record["terminal"], _, source = origin.partition(" ")
                if source.strip():
                    record["source"] = source.strip()
            if end:
                record["logout_at"] = end
            if status:
                record["status"] = status
            return record

        lines = self.parse_lines(data)
        if lines.data:
            lines.data = [
                line
                for line in lines.data
                if not re.match(r"\S+\s+begins\s", line)
            ]
        return self.parse_records(lines, convert_login_event, "last/lastb")

    def parse_user_sessions(self, data: bytes, tool: str) -> ParsingResult:
        def convert_user_session(line: str) -> dict:
            if tool == "who":
                record = parser_helper.build_who_record(line.split())
            elif tool == "w":
                (
                    user,
                    terminal,
                    source,
                    login,
                    idle,
                    job_cpu,
                    process_cpu,
                    command,
                ) = line.split(maxsplit=7)
                record = dict(
                    user=user,
                    terminal=terminal,
                    source=source,
                    login=login,
                    idle=idle,
                    job_cpu=job_cpu,
                    process_cpu=process_cpu,
                    command=command,
                )
            elif tool == "list-users":
                uid, user, *rest = line.split(maxsplit=2)
                record = {
                    "uid": int(uid),
                    "user": user,
                    **({"details": rest[0]} if rest else {}),
                }
            else:
                session, uid, user, seat, terminal, *rest = line.split(
                    maxsplit=5
                )
                record = {
                    "session": session,
                    "uid": int(uid),
                    "user": user,
                    "seat": seat,
                    "terminal": terminal,
                    **({"details": rest[0]} if rest else {}),
                }
            return record

        return self.parse_records(
            self.parse_lines(data), convert_user_session, tool
        )

    def parse_last_login(self, data: bytes) -> ParsingResult:
        def convert_last_login(line: str) -> dict:
            if line.endswith(("**Never logged in**", "Never logged in")):
                return {"user": line.split(maxsplit=1)[0], "last_login": None}
            match = re.fullmatch(
                r"(\S+)\s+(.*?)\s+([A-Za-z]{3}\s+[A-Za-z]{3}\s+.+)", line
            )
            if match is None:
                raise ValueError("unexpected login format")
            user, position, when = match.groups()
            terminal, _, source = position.partition(" ")
            return dict(
                user=user,
                terminal=terminal,
                source=source.strip(),
                last_login=when,
            )

        lines = self.parse_lines(data)
        if lines.data and lines.data[0].startswith("Username "):
            lines.data = lines.data[1:]
        return self.parse_records(
            lines, convert_last_login, "lastlog/lastlog2"
        )

    def parse_password_status(self, data: bytes) -> ParsingResult:
        def convert_password_status(line: str) -> dict:
            user, status, changed, minimum, maximum, warning, inactive = (
                line.split()
            )
            return dict(
                user=user,
                status=status,
                last_change=changed,
                min_days=int(minimum),
                max_days=int(maximum),
                warning_days=int(warning),
                inactive_days=int(inactive),
            )

        return self.parse_records(
            self.parse_lines(data), convert_password_status, "passwd"
        )

    def parse_socket_rows(
        self, data: bytes, established: bool
    ) -> ParsingResult:
        def convert_socket(line: str) -> dict:
            fields = line.split(maxsplit=6)
            if established:
                fields = re.sub(r"^(?:tcp\s+)?(?:ESTAB\s+)?", "", line).split(
                    maxsplit=4
                )
                protocol, state = "tcp", "ESTAB"
            else:
                protocol, state, *fields = fields
            receive, send, local, peer, *extra = fields
            record = dict(
                protocol=protocol,
                state=state,
                receive_queue=int(receive),
                send_queue=int(send),
                local=parse_socket_endpoint(local),
                peer=parse_socket_endpoint(peer),
            )
            if extra:
                details = extra[0]
                processes = re.findall(
                    r'"((?:[^"\\]|\\.)*)",pid=(\d+),fd=(\d+)', details
                )
                if processes:
                    record["processes"] = [
                        dict(name=name, pid=int(pid), fd=int(fd))
                        for name, pid, fd in processes
                    ]
                for field, value in re.findall(
                    r"(?:^|\s)(uid|ino|sk|cgroup):(\S+)", details
                ):
                    record[field] = (
                        int(value)
                        if field in ("uid", "ino") and value.isdecimal()
                        else value
                    )
                record["details"] = details
            return record

        return self.parse_records(
            self.parse_lines(data), convert_socket, "ss sockets"
        )

    def parse_socket_summary(self, data: bytes) -> ParsingResult:
        lines = self.parse_lines(data)
        if lines.data is None:
            return lines

        malformed = lines.status == ParsingStatus.PARTIAL
        parsed: dict[str, dict[str, int | dict[str, int]]] = {}
        columns = []
        missing_transport_header = False
        for line in lines.data:
            if line == DECODING_ERROR:
                missing_transport_header = not columns
                continue
            if line.startswith("Transport"):
                columns = line.lower().split()[1:]
                transports: dict[str, int | dict[str, int]] = {}
                parsed["transports"] = transports
            elif match := re.fullmatch(
                r"(\w+):\s+(\d+)(?:\s+\((.*)\))?", line
            ):
                name, count, details = match.groups()
                result: dict[str, int | dict[str, int]] = {"total": int(count)}
                if details:
                    result.update(
                        {
                            label: int(value)
                            for label, value in re.findall(
                                r"(\w+)\s+(\d+)", details
                            )
                        }
                    )
                parsed[name.lower()] = result
            elif columns or (
                missing_transport_header
                and re.match(r"^(?:RAW|UDP|TCP|INET|FRAG)\s+", line)
            ):
                name, *values = line.split()
                # ss -s uses this fixed order for its standard transport rows.
                row_columns = columns or ["total", "ip", "ipv6"]
                if len(values) == len(row_columns) and all(
                    value.isdecimal() or value == "-" for value in values
                ):
                    transports = parsed.setdefault("transports", {})
                    transports[name] = {
                        key: int(value)
                        for key, value in zip(row_columns, values, strict=True)
                        if value != "-"
                    }
                else:
                    malformed = True
                    self.logger.debug(
                        "ss summary: expected numeric transport columns, got an invalid row, continued"
                    )
            else:
                malformed = True
                self.logger.debug(
                    "ss summary: expected a summary or transport row, got an unrecognized row, continued"
                )
        if malformed and not any(parsed.values()):
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        return self.get_parsing_result(parsed, malformed)

    def parse_package_upgrades(self, data: bytes) -> ParsingResult:
        def convert_package_upgrade(line: str) -> dict:
            package_source, version, architecture, *extra = line.split(
                maxsplit=3
            )
            package, source = package_source.rsplit("/", 1)
            record = dict(
                package=package,
                version=version,
                architecture=architecture,
                source=source,
            )
            if extra:
                match = re.fullmatch(r"\[upgradable from: (.+)\]", extra[0])
                if match:
                    record["installed_version"] = match[1]
                else:
                    record["details"] = extra[0]
            return record

        lines = self.parse_lines(data)
        if lines.data:
            lines.data = [line for line in lines.data if line != "Listing..."]
        return self.parse_records(
            lines, convert_package_upgrade, "apt upgrades"
        )

    def parse_installed_packages(self, data: bytes) -> ParsingResult:
        def convert_installed_package(line: str) -> dict:
            package, version, status, architecture = line.split("\t")
            return dict(
                package=package,
                version=version,
                status=status,
                architecture=architecture,
            )

        return self.parse_records(
            self.parse_lines(data), convert_installed_package, "dpkg-query"
        )

    def parse_package_policy(self, data: bytes) -> ParsingResult:
        lines = self.parse_lines(data)
        if lines.data is None:
            return lines

        malformed = lines.status == ParsingStatus.PARTIAL
        sources: list[dict[str, int | str]] = []
        pinned_packages: list[str] = []
        source: dict[str, int | str] | None = None
        pinned = False
        source_context_lost = False
        for line in lines.data:
            if line == DECODING_ERROR:
                source = None
                source_context_lost = True
                continue
            if line in ("Package files:", "Pinned packages:"):
                pinned = pinned or line == "Pinned packages:"
                continue
            if pinned or (
                source_context_lost
                and re.fullmatch(r"\S+ -> \S+ with priority -?\d+", line)
            ):
                pinned = True
                pinned_packages.append(line)
            elif match := re.fullmatch(r"(-?\d+)\s+(.*)", line):
                source = dict(priority=int(match[1]), source=match[2])
                sources.append(source)
                source_context_lost = False
            elif line.startswith(("release ", "origin ")) and (
                source is not None or source_context_lost
            ):
                if source is None: continue  # fmt: skip
                key, _, value = line.partition(" ")
                source[key] = value
            else:
                malformed = True
                self.logger.debug(
                    "apt-cache policy: expected a package source, got an unrecognized line, continued"
                )
        result = {"sources": sources, "pinned_packages": pinned_packages}
        if malformed and not any(result.values()):
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        return self.get_parsing_result(result, malformed)

    def parse_snap_packages(self, data: bytes) -> ParsingResult:
        def convert_snap_package(line: str) -> dict:
            name, version, revision, channel, publisher, notes = line.split(
                maxsplit=5
            )
            return dict(
                name=name,
                version=version,
                revision=revision,
                channel=channel,
                publisher=publisher,
                notes=notes,
            )

        lines = self.parse_lines(data)
        if lines.data and lines.data[0].startswith("Name "):
            lines.data = lines.data[1:]
        return self.parse_records(lines, convert_snap_package, "snap list")

    def parse_package_verification(self, data: bytes) -> ParsingResult:
        def convert_verification_entry(line: str) -> dict:
            flags, remainder = line.split(maxsplit=1)
            kind: str | None
            kind, _, path = remainder.partition(" ")
            if kind not in ("c", "d", "g", "l", "r"):
                path, kind = remainder, None
            if not path:
                raise ValueError("missing file path")
            return dict(
                flags=flags,
                path=path.strip(),
                **({"type": kind} if kind else {}),
            )

        return self.parse_records(
            self.parse_lines(data), convert_verification_entry, "dpkg verify"
        )

    def parse_dnf_upgrades(self, data: bytes) -> ParsingResult:
        lines = self.parse_lines(data, strip=False)
        if lines.data is None:
            return lines

        upgrades: list[dict] = []
        malformed = lines.status == ParsingStatus.PARTIAL
        obsoleting = False
        replacement: dict | None = None
        for line in lines.data:
            if line == DECODING_ERROR:
                replacement = None
                continue
            row = line.strip()
            if parser_helper.is_dnf_progress(row): continue  # fmt: skip
            if row == "Obsoleting Packages":
                obsoleting = True
                replacement = None
                continue

            match = re.fullmatch(r"([^\s]+)\.([\w]+)\s+(\S+-\S+)\s+(\S+)", row)
            if match is None or (
                obsoleting and line[0].isspace() and replacement is None
            ):
                malformed = True
                replacement = None
                self.logger.debug(
                    "dnf check-update: expected a package, version and repository, skipped an invalid row"
                )
                continue

            record = dict(
                package=match[1],
                architecture=match[2],
                version=match[3],
                source=match[4],
            )
            if obsoleting and line[0].isspace():
                replacement.setdefault("obsoletes", []).append(record)
            else:
                upgrades.append(record)
                replacement = record

        return self.get_parsing_result(upgrades, malformed)

    def parse_dnf_repositories(self, data: bytes) -> ParsingResult:  # noqa: C901
        lines = self.parse_lines(data, strip=False)
        if lines.data is None:
            return lines

        repositories: list[dict[str, list[str]]] = []
        source: dict[str, list[str]] | None = None
        previous_values: list[str] | None = None
        total_packages = None
        malformed = lines.status == ParsingStatus.PARTIAL
        for line in lines.data:
            row = line.strip()
            if row == DECODING_ERROR:
                source = None
                previous_values = None
                continue
            field, _, value = row.partition(":")
            field, value = field.rstrip(), value.strip()
            if field in (
                "Loaded plugins",
                "DNF version",
                "cachedir",
            ) or parser_helper.is_dnf_progress(row):
                continue
            if field == "Repo-id":
                source = {"id": [value]} if value else None
                previous_values = None
                if source is not None:
                    repositories.append(source)
                    continue
            elif (
                field == "Total packages"
                and value.replace(",", "").isdecimal()
            ):
                total_packages = int(value.replace(",", ""))
                source = None
                previous_values = None
                continue
            elif (
                source is not None
                and (field.startswith("Repo-") or field == "Updated")
                and value
            ):
                key = field.removeprefix("Repo-").lower().replace("-", "_")
                previous_values = source.setdefault(key, [])
                previous_values.append(value)
                continue
            elif (
                previous_values
                and line[0].isspace()
                and not field.startswith("Repo-")
            ):
                previous_values[-1] += " " + row
                continue

            malformed = True
            previous_values = None
            self.logger.debug(
                "dnf repolist: expected a repository field or summary, skipped an invalid row"
            )

        details: dict[str, int | list[dict]] = {
            "sources": [
                parser_helper.normalize_dnf_repository(repo)
                for repo in repositories
            ]
        }
        if total_packages is not None:
            details["total_packages"] = total_packages
        if malformed and not repositories and total_packages is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        return self.get_parsing_result(details, malformed)

    def parse_rpm_packages(self, data: bytes) -> ParsingResult:
        def convert_rpm_package(line: str) -> dict:
            package, version, architecture = line.split("\t")
            if not all((package, version, architecture)):
                raise ValueError(
                    "missing package name, version or architecture"
                )
            return dict(
                package=package, version=version, architecture=architecture
            )

        return self.parse_records(
            self.parse_lines(data), convert_rpm_package, "rpm query"
        )

    def parse_rpm_verification(self, data: bytes) -> ParsingResult:
        def convert_rpm_verification(line: str) -> dict:
            match = parser_helper.RPM_VERIFICATION_ROW.fullmatch(line)
            if match is None:
                raise ValueError(
                    "expected verification flags and an absolute file path"
                )
            flags, kind, path = match.group("flags", "kind", "path")
            record = {"flags": flags, "path": path}
            if kind:
                record["type"] = kind
            if flags == "missing":
                path, separator, reason = path.rpartition(" (")
                if separator and reason.endswith(")"):
                    reason = reason[:-1]
                    record["path"] = path
                    record["reason"] = reason
                    if reason in (
                        "Permission denied",
                        "Operation not permitted",
                    ):
                        record["status"] = "denied"
                    elif reason == "No such file or directory":
                        record["status"] = "missing"
                    else:
                        record["status"] = "incomplete"
                else:
                    record["status"] = "missing"
            elif "?" in flags:
                record["status"] = "incomplete"
            else:
                record["status"] = (
                    "verified" if flags == "." * len(flags) else "different"
                )
            return record

        parsed = self.parse_records(
            self.parse_lines(data), convert_rpm_verification, "rpm verify"
        )
        if parsed.data and any(
            row["status"] in ("denied", "incomplete") for row in parsed.data
        ):
            return ParsingResult(
                data=parsed.data, status=ParsingStatus.PARTIAL
            )
        return parsed

    def parse_crontab(self, data: bytes, system: bool) -> ParsingResult:
        def convert_crontab_entry(line: str) -> dict:
            if re.match(r"[A-Za-z_][A-Za-z_0-9]*\s*=", line):
                name, _, value = line.partition("=")
                return dict(variable=name.strip(), value=value.strip())
            count = 1 if line.startswith("@") else 5
            parts = line.split(maxsplit=count + int(system))
            if len(parts) != count + int(system) + 1:
                raise ValueError("incomplete crontab entry")
            record = dict(schedule=" ".join(parts[:count]), command=parts[-1])
            if system:
                record["user"] = parts[count]
            return record

        lines = self.parse_lines(data)
        if lines.data:
            lines.data = [
                line for line in lines.data if not line.startswith("#")
            ]
        return self.parse_records(lines, convert_crontab_entry, "crontab")

    def parse_journal_disk_usage(self, data: bytes) -> ParsingResult:
        lines = self.parse_lines(data)
        if lines.data is None:
            return lines
        line = self.get_single_line(lines.data, "journalctl disk usage lines")
        if line is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)

        match = re.fullmatch(
            r".+? ([0-9]+(?:\.[0-9]+)?)([BKMGTPE]?) (?:in the file system|on disk)\.?",
            line,
        )
        result = (
            {"amount": float(match[1]), "unit": match[2] or "B"}
            if match
            else {"description": line}
        )
        return ParsingResult(data=result, status=lines.status)

    def parse_authentication_log(self, data: bytes) -> ParsingResult:
        def convert_auth_entry(line: str) -> dict:
            match = re.fullmatch(
                r"(\d{4}-\d\d-\d\dT\S+|[A-Z][a-z]{2}\s+\d{1,2}\s+\d\d:\d\d:\d\d)\s+"
                r"(\S+)\s+([^\s:\[]+)(?:\[(\d+)\])?:\s*(.*)",
                line,
            )
            if match is None:
                return {"message": line}
            timestamp, host, program, pid, message = match.groups()
            record = dict(
                timestamp=timestamp,
                host=host,
                program=program,
                message=message,
            )
            if pid:
                record["pid"] = int(pid)
            return record

        return self.parse_records(
            self.parse_lines(data), convert_auth_entry, "auth.log"
        )

    def parse_process_rows(
        self, data: bytes, identities: bool = False
    ) -> ParsingResult:
        def convert_process(line: str) -> dict:
            if identities:
                pid, ppid, ruid, rgid, euid, egid, arguments = line.split(
                    maxsplit=6
                )
                return dict(
                    pid=int(pid),
                    ppid=int(ppid),
                    ruid=int(ruid),
                    rgid=int(rgid),
                    euid=int(euid),
                    egid=int(egid),
                    arguments=arguments,
                )
            pid, ppid, euid, egid, state, cpu, memory, command = line.split(
                maxsplit=7
            )
            return dict(
                pid=int(pid),
                ppid=int(ppid),
                euid=int(euid),
                egid=int(egid),
                state=state,
                cpu_percent=float(cpu),
                memory_percent=float(memory),
                command=command,
            )

        return self.parse_records(
            self.parse_lines(data), convert_process, "ps"
        )

    def parse_systemd_overrides(self, data: bytes) -> ParsingResult:
        text = self.decode_utf8(data)
        if text is None:
            return ParsingResult(data=None, status=ParsingStatus.INVALID)
        lines = [line for line in text.splitlines() if line.strip()]
        malformed = False
        output = []
        for line in lines:
            if re.fullmatch(r"\d+ overridden configuration files? found\.", line): continue  # fmt: skip
            if match := re.fullmatch(r"\[([A-Z]+)\]\s+(.*)", line):
                status, paths = match.groups()
                path, separator, target = paths.partition(" → ")
                if not separator:
                    path, separator, target = paths.partition(" -> ")
                row: dict[str, str | list[str]] = dict(
                    status=status.lower(), path=path
                )
                if separator:
                    row["target"] = target
                output.append(row)
                diff_lines: list[str] = []
            elif output:
                diff_lines.append(line)
                output[-1]["diff"] = diff_lines
            else:
                malformed = True
                self.logger.debug(
                    "systemd-delta: expected an override, got an unrecognized line, continued"
                )
        return self.get_parsing_result(output, malformed)

    # LOGIC

    def add_data(
        self, category: Categories, key: str, result: ParsingResult
    ) -> None:
        self.report.data.setdefault(category, {})[key] = result.data

    def add_issue(
        self,
        category: Categories,
        key: str,
        result: CommandResult,
        parsing_status: ParsingStatus | None,
    ) -> None:
        issue: dict[
            ReportField, CommandStatus | ParsingStatus | str | int | None
        ] = {
            ReportField.COMMAND_STATUS: result.status,
            ReportField.PARSING_STATUS: parsing_status,
        }
        if result.returncode is not None:
            issue[ReportField.RETURNCODE] = result.returncode
        if result.reason is not None:
            issue[ReportField.REASON] = result.reason.value
        if result.error:
            issue[ReportField.ERROR] = result.error
        if stderr := result.stderr.decode("utf-8", errors="replace").strip():
            issue[ReportField.STDERR] = stderr
        self.report.issues.setdefault(category, {})[key] = issue

    def parse_collection(self, results: CollectionResult) -> None:

        category = results.category
        get_key_function = getattr(parser_helper, f"get_{category.value}_key")
        parsing_methods = self.parsing_methods[category]

        for result in results.results:
            key = get_key_function(result.command)
            tool = next(iter(parser_helper.remove_sudo(result.command)), "")
            parse_method = parsing_methods.get(
                (key, tool), parsing_methods.get(key)
            )
            if key is None or parse_method is None:
                self.add_issue(
                    category,
                    key if key is not None else shlex.join(result.command),
                    result,
                    ParsingStatus.UNSUPPORTED,
                )
                self.logger.debug(
                    f"{category.value}: unsupported command {result.command}, marked unsupported and continued"
                )
                self.report.statuses.append(ParsingStatus.UNSUPPORTED)
                continue

            output = result.stdout
            if (
                key == PackagesKey.PACKAGE_VERIFICATION
                and tool == "rpm"
                and result.stderr.strip()
                and (
                    result.status == CommandStatus.SUCCESS
                    or any(
                        parser_helper.RPM_VERIFICATION_ROW.fullmatch(line)
                        for line in parser_helper.rpm_verification_lines(
                            result.stderr
                        )
                    )
                )
            ):
                output = b"\n".join((output, result.stderr))
            if result.status != CommandStatus.SUCCESS and not output.strip():
                self.add_issue(category, key, result, None)
                continue

            parsing_result = parse_method(output)
            if (
                key == PackagesKey.UPGRADES
                and tool == "dnf"
                and result.returncode == DNF_UPDATES_AVAILABLE
                and parsing_result.data == []
            ):
                self.logger.debug(
                    "dnf check-update: exit status indicated available updates but no rows were present"
                )
                parsing_result = ParsingResult(None, ParsingStatus.INVALID)
            self.report.statuses.append(parsing_result.status)
            if (
                result.status != CommandStatus.SUCCESS
                or parsing_result.status != ParsingStatus.SUCCESS
                or (tool == "journalctl" and result.stderr.strip())
                or (
                    tool == "dnf"
                    and any(
                        line.strip()
                        and not parser_helper.is_dnf_progress(line.strip())
                        for line in result.stderr.decode(
                            "utf-8", errors="replace"
                        ).splitlines()
                    )
                )
            ):
                self.add_issue(category, key, result, parsing_result.status)
            if parsing_result.data is not None:
                self.add_data(category, key, parsing_result)

    def parse(self) -> ParsedReportResult:
        self.report = ParsedReportResult(
            metadata=self.results.metadata, timestamp=self.results.timestamp
        )
        for collection in self.results.structured:
            self.parse_collection(collection)
        return self.report
