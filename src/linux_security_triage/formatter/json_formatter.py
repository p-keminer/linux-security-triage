import json
from pathlib import Path

from linux_security_triage.datastructures.models import ParsedReportResult
from linux_security_triage.formatter.base_formatter import Formatter


class JsonFormatter(Formatter):
    def __init__(
        self, result: ParsedReportResult | None, report_path: Path | None
    ) -> None:
        super().__init__(result, report_path=report_path)

    def set_format(self) -> str:
        return "json"

    def format_data(self, data: dict | list) -> str:
        if self.result is None:
            raise ValueError("Formatter Results are not initalized")
        return json.dumps(data, indent=4, ensure_ascii=False, allow_nan=False)
