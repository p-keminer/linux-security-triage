from pathlib import Path
from subprocess import CompletedProcess

TEST_BIN = Path("/triage-test-tools")


def tool_path(program: str) -> str:
    return str(TEST_BIN / program)


def command_key(argv: list[str]) -> tuple[str, ...]:
    program, *arguments = argv
    name = Path(program).name
    if name == "sudo" and len(arguments) > 1 and arguments[0] == "-n":
        arguments[1] = Path(arguments[1]).name
    return (name, *arguments)


def completed(command, stdout=b"", stderr=b"", returncode=0):
    return CompletedProcess(command, returncode, stdout, stderr)


def with_locale_response(respond):
    def execute(command, **options):
        if command_key(command)[0] == "locale":
            return completed(command, b"C.utf8\n")
        return respond(command, **options)

    return execute
