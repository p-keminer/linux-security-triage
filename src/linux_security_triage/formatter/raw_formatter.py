from pathlib import Path

from linux_security_triage.datastructures.models import (
    CommandResult,
    ReportResult,
)
from linux_security_triage.formatter.base_formatter import (
    Formatter,
    get_section,
)


class RawFormatter(Formatter):
    def __init__(
        self, result: ReportResult | None, report_path: Path | None
    ) -> None:
        super().__init__(result, report_path=report_path)

    def get_commandline(self, result: CommandResult) -> str | None:
        if self.result is None:
            raise ValueError("Formatter Results are not initalized")
        return (
            self.result.metadata.username
            + "@"
            + self.result.metadata.hostname
            + ":"
            + self.result.metadata.path
            + "$ "
            + " ".join(result.command)
        )

    def set_format(self) -> str:
        return "txt"

    def format_data(self, data: dict | list) -> str:

        out = []
        for collections in data:
            out.append(get_section(collections.title))
            for results in collections.results:
                out.append(f"\n{self.get_commandline(results)}\n\n")
                code = (
                    results.returncode
                    if results.returncode is not None
                    else "n/a"
                )
                out.append(
                    f"status: {results.status.value}\nexit code: {code}\n"
                )
                if results.reason is not None:
                    out.append(f"reason: {results.reason.value}\n")
                if bool(results.stdout):
                    stdout = results.stdout.decode(
                        "utf-8", errors="replace"
                    ).replace("\0", r"\0")
                    out.append(f"stdout:\n{stdout}\n")
                if bool(results.stderr):
                    stderr = results.stderr.decode(
                        "utf-8", errors="replace"
                    ).replace("\0", r"\0")
                    out.append(f"stderr:\n{stderr}\n")
                if bool(results.error):
                    out.append(f"error:\n{results.error}\n")
        return "".join(out)
