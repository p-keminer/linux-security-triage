import copy
import json
import logging

import pytest

from linux_security_triage.datastructures.dictionaries import COMMANDS
from linux_security_triage.datastructures.enums import (
    Categories,
    CommandStatus,
    ParsingStatus,
)
from linux_security_triage.datastructures.models import (
    CollectionResult,
    CommandResult,
    ParsingResult,
    ReportResult,
    SystemMetaData,
)
from linux_security_triage.helper.parser_helper import get_status_key
from linux_security_triage.parser.parser import TriageParser


def parse_collection(collection):
    report = ReportResult(
        SystemMetaData("", "", ""), "", structured=[collection]
    )
    return TriageParser(report).parse()


def collection_data(collection):
    return parse_collection(collection).data.get(collection.category, {})


HEADER = b"1B-blocks Used Avail Use% Mounted on\n"
MEMORY = b"total used free shared buff/cache available\nMem: 10 2 3 0 5 7\nSwap: 1 0 1\n"
EXPECTED = {
    "os_release": "cat",
    "hostname": "hostnamectl",
    "uptime_load": "cat",
    "memory": "free",
    "disk_usage": "df",
    "block_devices": "lsblk",
    "time_settings": "timedatectl",
    "kernel": "uname",
    "cpu": "lscpu",
    "mounts": "findmnt",
}

STATUS_COMMANDS = {
    get_status_key(argv): argv
    for argv in COMMANDS["structured"]["status"]["verbose"]
}


def status_collection(title="STATUS NORMAL", **outputs):
    return CollectionResult(
        Categories.STATUS,
        title,
        [
            CommandResult(
                STATUS_COMMANDS[key][:],
                3,
                CommandStatus.SUCCESS,
                0,
                stdout=data,
            )
            for key, data in outputs.items()
        ],
    )


def test_all_status_keys():
    modes = COMMANDS["structured"]["status"]
    assert list(map(get_status_key, modes["normal"])) == list(EXPECTED)[:7]
    assert list(map(get_status_key, modes["verbose"])) == list(EXPECTED)
    assert {key: argv[0] for key, argv in STATUS_COMMANDS.items()} == EXPECTED


@pytest.mark.parametrize(
    "command", [[], ["cat", "/proc/loadavg"], ["echo", "/etc/os-release"]]
)
def test_unknown_commands(command):
    assert get_status_key(command) is None


def test_os_release_quoting(parser):
    data = r"""# Skip this
ID=ubuntu
PRETTY_NAME="  Distro \"LTS\" \$HOME \x60 back\\slash \q  "
SINGLE='a # still ; = literal \ value'
EMPTY=""
PLAIN_EMPTY=
UNQUOTED=escaped\"quote
SPACES='   '
HASH="a # b"
UNICODE="Grüße"
ID=debian
BROKEN='one' "two"
MISSING="quote
"""
    data = data.encode().replace(b"\\x60", bytes([92, 96]))
    result = parser.parse_os_release(data)
    assert result.status is ParsingStatus.PARTIAL
    actual = result.data
    assert actual == {
        "ID": "debian",
        "PRETTY_NAME": '  Distro "LTS" $HOME ' + chr(96) + r" back\slash \q  ",
        "SINGLE": r"a # still ; = literal \ value",
        "EMPTY": "",
        "PLAIN_EMPTY": "",
        "UNQUOTED": 'escaped"quote',
        "SPACES": "   ",
        "HASH": "a # b",
        "UNICODE": "Grüße",
    }


def test_os_release_invalid_utf8_and_empty(parser):
    assert parser.parse_os_release(b"NAME=\xff") == ParsingResult(
        None, ParsingStatus.INVALID
    )
    assert parser.parse_os_release(b"# comment\n\n").data == {}


def test_os_release_never_expands_values():
    actual = collection_data(
        status_collection(os_release=b'NAME="$(literal) $UNSET"\n')
    )
    assert actual == {"os_release": {"NAME": "$(literal) $UNSET"}}


def test_time_settings_preserve_strings_and_quotes():
    actual = collection_data(
        status_collection(
            time_settings=b'Timezone=UTC\nLocalRTC=no\nNTP=yes\nNTPSynchronized=no\nExtra="a=b"\n'
        )
    )
    assert actual == {
        "time_settings": {
            "Timezone": "UTC",
            "LocalRTC": "no",
            "NTP": "yes",
            "NTPSynchronized": "no",
            "Extra": '"a=b"',
        }
    }


def test_invalid_assignments_omitted_and_comment_only_kept():
    missing = status_collection(
        os_release=b'A="unterminated', time_settings=b"not an assignment"
    )
    assert collection_data(missing) == {}
    empty = status_collection(os_release=b"# comment\n", time_settings=b"")
    assert collection_data(empty) == {"os_release": {}, "time_settings": {}}


def test_memory_standard_and_zero_values(parser):
    assert parser.parse_memory(MEMORY).data == {
        "memory": {
            "total": 10,
            "used": 2,
            "free": 3,
            "shared": 0,
            "buff/cache": 5,
            "available": 7,
        },
        "swap": {"total": 1, "used": 0, "free": 1},
    }


def test_memory_dynamic_columns_and_unavailable_values(parser):
    data = b" available total used buffers cache free\nMem: N/A 100 0 10 - 50\nSwap: 0 - 0\n"
    assert parser.parse_memory(data).data == {
        "memory": {"total": 100, "used": 0, "buffers": 10, "free": 50},
        "swap": {"total": 0, "free": 0},
    }
    assert parser.parse_memory(
        b"free total used\nMem: 5 10 5\nSwap: - n/a -\n"
    ).data == {
        "memory": {"free": 5, "total": 10, "used": 5},
        "swap": {},
    }


def test_memory_empty_and_header_only(parser):
    for data in (b"", b"\n \n", b"total used free\n"):
        assert parser.parse_memory(data).data == {}
    assert parser.parse_memory(
        b"total used free\nMem: 1 2\n"
    ) == ParsingResult(None, ParsingStatus.INVALID)
    assert parser.parse_memory(b"Mem: 1 2 3\n") == ParsingResult(
        None, ParsingStatus.INVALID
    )
    assert parser.parse_memory(
        b"total total free\nMem: 1 2 3\n"
    ) == ParsingResult(None, ParsingStatus.INVALID)
    assert parser.parse_memory(b"\xff") == ParsingResult(
        None, ParsingStatus.INVALID
    )


def test_memory_invalid_rows_do_not_hide_valid_rows(parser):
    for values in (b"10 invalid 0", b"10 2.5 0", b"10 -2 0", b"10 2"):
        data = b"total used free\nMem: " + values + b"\nSwap: 4 0 4\n"
        assert parser.parse_memory(data).data == {
            "swap": {"total": 4, "used": 0, "free": 4}
        }


def test_memory_keeps_known_rows_when_an_extra_row_is_unrecognized(parser):
    assert parser.parse_memory(
        b"total used free\nMem: 10 2 8\nZswap: 1 1 0\nSwap: 4 0 4\n"
    ) == ParsingResult(
        {
            "memory": {"total": 10, "used": 2, "free": 8},
            "swap": {"total": 4, "used": 0, "free": 4},
        },
        ParsingStatus.PARTIAL,
    )


def test_disk_unchanged_bytes_and_mountpoint_spaces(parser):
    data = (
        HEADER
        + "1081101176832 38422810624 987686010880 4% /mnt/Ordner mit  Leerzeichen ä  \n".encode()
    )
    assert parser.parse_disk_usage(data).data == [
        {
            "size": 1081101176832,
            "used": 38422810624,
            "available": 987686010880,
            "usage_percent": 4,
            "mountpoint": "/mnt/Ordner mit  Leerzeichen ä  ",
        }
    ]


def test_disk_missing_fields_zero_and_overcommit(parser):
    data = HEADER + b"- 0 N/A - /mnt/a\n100 102 -2 102% /mnt/b\n- - - - -\n"
    assert parser.parse_disk_usage(data).data == [
        {"used": 0, "mountpoint": "/mnt/a"},
        {
            "size": 100,
            "used": 102,
            "available": -2,
            "usage_percent": 102,
            "mountpoint": "/mnt/b",
        },
        {},
    ]


def test_disk_invalid_rows_do_not_hide_valid_rows(parser):
    invalid_rows = (
        b"1 x 3 4% /mnt/a\n",
        b"1 2 3 4 /mnt/a\n",
        b"1 2 3 4.5% /mnt/a\n",
        b"1 2 3 4%\n",
        b"2 3 /mnt/a\n",
        b"1 2 3 % /mnt/a\n",
    )
    expected = [
        {
            "size": 10,
            "used": 0,
            "available": 10,
            "usage_percent": 0,
            "mountpoint": "/",
        }
    ]
    for row in invalid_rows:
        assert parser.parse_disk_usage(HEADER + row) == ParsingResult(
            None, ParsingStatus.INVALID
        )
        assert (
            parser.parse_disk_usage(HEADER + row + b"10 0 10 0% /\n").data
            == expected
        )


def test_disk_empty_and_incomplete(parser):
    for data in (b"", b"\n", HEADER):
        assert parser.parse_disk_usage(data).data == []
    assert parser.parse_disk_usage(b"head\n") == ParsingResult(
        None, ParsingStatus.INVALID
    )
    assert parser.parse_disk_usage(b"10 0 10 0% /\n") == ParsingResult(
        None, ParsingStatus.INVALID
    )
    assert parser.parse_disk_usage(
        HEADER + b"10 0 10 0% /\xff\n"
    ) == ParsingResult(None, ParsingStatus.INVALID)


def test_kernel(parser):
    assert parser.parse_kernel(
        b" Linux  6.6.87.2-microsoft-standard-WSL2 x86_64\n"
    ).data == {
        "name": "Linux",
        "release": "6.6.87.2-microsoft-standard-WSL2",
        "architecture": "x86_64",
    }
    for data in (
        b"",
        b"Linux",
        b"Linux release",
        b"Linux release x86_64 extra",
        b"\xff",
    ):
        assert parser.parse_kernel(data) == ParsingResult(
            None, ParsingStatus.INVALID
        )


def test_uptime_shape_and_numeric_types(parser):
    assert parser.parse_uptime_load(
        b"12.5 20.25\n0.12 0.34 0.56 1/200 233\n"
    ).data == {
        "uptime_seconds": 12.5,
        "idle_seconds": 20.25,
        "load_1m": 0.12,
        "load_5m": 0.34,
        "load_15m": 0.56,
        "running_tasks": 1,
        "total_tasks": 200,
        "last_pid": 233,
    }


def test_uptime_rejects_malformed_input(parser):
    for data in (
        b"",
        b"\xff",
        b"1 2\n",
        b"1\n3 4 5 1/2 3",
        b"1 2\n3 4 5 1/2",
        b"1 2\n3 4 5 1-2 3",
        b"1 2\n3 a 5 1/2 3",
        b"1 2\n3 4 5 1/a 3",
        b"1 2\n3 4 5 1/2 a",
    ):
        assert parser.parse_uptime_load(data) == ParsingResult(
            None, ParsingStatus.INVALID
        )


def test_status_nested_json_payloads_and_no_mutation():
    collection = status_collection(
        "STATUS VERBOSE",
        hostname=b'{"Hostname":"example","Machine":{"tags":[1,true,null]}}',
        block_devices=b'{"blockdevices":[{"children":[{"mountpoints":[null,"/home"]}]}]}',
        cpu=b'{"lscpu":[{"field":"Architecture:","data":"x86_64"}]}',
        mounts=b'{"filesystems":[{"target":"/","children":[{"target":"/mnt"}]}]}',
    )
    before = copy.deepcopy(collection)
    expected = {
        get_status_key(result.command): json.loads(result.stdout)
        for result in collection.results
    }
    assert collection_data(collection) == expected
    assert collection == before


def test_status_accepts_empty_lists_and_empty_dicts():
    collection = status_collection(
        "STATUS VERBOSE",
        hostname=b"{}",
        block_devices=b"[]",
        cpu=b"[]",
        mounts=b"{}",
        memory=b"",
        disk_usage=HEADER,
    )
    assert collection_data(collection) == {
        "hostname": {},
        "block_devices": [],
        "cpu": [],
        "mounts": {},
        "memory": {},
        "disk_usage": [],
    }


def test_status_invalid_json_and_invalid_utf8():
    for data in (b"", b"{", b'{"value":', b"null", b"\xff"):
        result = collection_data(
            status_collection(hostname=data, os_release=b"ID=ok")
        )
        assert result == {"os_release": {"ID": "ok"}}


def test_status_failed_commands_and_unknowns(parser):
    collection = CollectionResult(
        Categories.STATUS,
        "STATUS NORMAL",
        [
            CommandResult(
                ["cat", "/etc/os-release"],
                3,
                CommandStatus.SUCCESS,
                0,
                stdout=b"ID=ok",
            ),
            CommandResult(
                ["free", "-b"], 3, CommandStatus.FAILED, 1, stdout=MEMORY
            ),
            CommandResult(
                ["df", "-B1", "--output=size,used,avail,pcent,target"],
                3,
                CommandStatus.TIMEOUT,
                stdout=HEADER,
                error="timeout",
            ),
            CommandResult(
                ["timedatectl", "show"],
                3,
                CommandStatus.FAILED,
                1,
                stdout=b"NTP=yes",
            ),
            CommandResult(
                ["unknown"], 3, CommandStatus.SUCCESS, 0, stdout=b"{}"
            ),
        ],
    )
    before = copy.deepcopy(collection)
    report = parse_collection(collection)

    assert report.data["status"] == {
        "os_release": {"ID": "ok"},
        "memory": parser.parse_memory(MEMORY).data,
        "disk_usage": [],
        "time_settings": {"NTP": "yes"},
    }
    assert report.issues["status"] == {
        "memory": {
            "command_status": "failed",
            "parsing_status": "success",
            "returncode": 1,
        },
        "disk_usage": {
            "command_status": "timeout",
            "parsing_status": "success",
            "error": "timeout",
        },
        "time_settings": {
            "command_status": "failed",
            "parsing_status": "success",
            "returncode": 1,
        },
        "unknown": {
            "command_status": "success",
            "parsing_status": "unsupported",
            "returncode": 0,
        },
    }
    assert collection == before


def test_wrong_category_and_empty_collection():
    network = CollectionResult(Categories.NETWORK, "NETWORK NORMAL")
    assert Categories.STATUS not in parse_collection(network).data
    assert (
        collection_data(CollectionResult(Categories.STATUS, "STATUS NORMAL"))
        == {}
    )


def test_status_logging_only_reports_failures(caplog):
    with caplog.at_level(logging.DEBUG, logger=TriageParser.__module__):
        collection_data(
            status_collection(
                os_release=b"ID=test",
                uptime_load=b"1 2\n0 0 0 1/2 3",
                memory=MEMORY,
                disk_usage=HEADER,
                hostname=b"{}",
            )
        )
        assert not caplog.records
        collection_data(status_collection(hostname=b"broken"))

    assert len(caplog.records) == 1
    assert caplog.records[0].levelno == logging.DEBUG
    assert "parsing failed" in caplog.records[0].getMessage()


def test_network_regression_fixtures():
    collection = CollectionResult(
        Categories.NETWORK,
        "NETWORK VERBOSE",
        [
            CommandResult(
                ["ip", "-j", "address", "show"],
                3,
                CommandStatus.SUCCESS,
                0,
                stdout=b'[{"ifname":"eth0","addr_info":[{}]}]',
            ),
            CommandResult(
                ["ip", "-j", "neigh", "show"],
                3,
                CommandStatus.SUCCESS,
                0,
                stdout=b"[]",
            ),
            CommandResult(
                ["cat", "/etc/resolv.conf"],
                3,
                CommandStatus.SUCCESS,
                0,
                stdout=b"#comment\nnameserver 192.0.2.1 #primary\nsearch test.invalid\n",
            ),
            CommandResult(
                ["ip", "-j", "-4", "route", "show"],
                3,
                CommandStatus.FAILED,
                1,
                stdout=b"[]",
            ),
            CommandResult(
                ["ip", "-j", "-6", "route", "show"],
                3,
                CommandStatus.SUCCESS,
                0,
                stdout=b"\xff",
            ),
        ],
    )
    report = parse_collection(collection)
    assert report.issues["network"] == {
        "ipv4_routes": {
            "command_status": "failed",
            "parsing_status": "success",
            "returncode": 1,
        },
        "ipv6_routes": {
            "command_status": "success",
            "parsing_status": "invalid",
            "returncode": 0,
        },
    }
    assert report.data["network"] == {
        "ipv4_routes": [],
        "interfaces": [{"ifname": "eth0", "addr_info": [{}]}],
        "neighbors": [],
        "dns": {"nameservers": ["192.0.2.1"], "search": ["test.invalid"]},
    }
