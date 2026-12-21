import json

from datastructures.models import ParsedReportResult
from formatter.base_formatter import Formatter



class JsonFormatter(Formatter):
    def __init__(self, result: ParsedReportResult | None):
        super().__init__(result)

    def set_format(self) -> str:
        return "json"

    def format_data(self, data: dict | list) -> str:
        if self.result is None: raise ValueError("Formatter Results are not initalized")
        return json.dumps(data, indent=4, ensure_ascii=False, allow_nan=False)