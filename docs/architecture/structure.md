<a id="top"></a>
<a id="en-structure"></a>

## Structure

---

```text
linux-security-triage/
├── scripts/
│   ├── development/
│   │   ├── activate.sh
│   │   ├── deactivate.sh
│   │   └── pip-versions.sh
│   └── .gitkeep
├── src/
│   └── linux_security_triage/
│       ├── datastructures/
│       │   ├── __init__.py
│       │   ├── bytes.py
│       │   ├── commands.py
│       │   ├── dictionaries.py
│       │   ├── enums.py
│       │   └── models.py
│       ├── formatter/
│       │   ├── __init__.py
│       │   ├── base_formatter.py
│       │   ├── formatter_controller.py
│       │   ├── json_formatter.py
│       │   └── raw_formatter.py
│       ├── helper/
│       │   ├── __init__.py
│       │   ├── controller_helper.py
│       │   └── parser_helper.py
│       ├── logic/
│       │   ├── __init__.py
│       │   ├── collector.py
│       │   └── controller.py
│       ├── parser/
│       │   ├── __init__.py
│       │   └── parser.py
│       ├── __init__.py
│       ├── __main__.py
│       ├── config.py
│       ├── config.toml
│       └── triage.py
├── tests/
│   ├── fixtures/
│   │   ├── listeners.json
│   │   ├── logs-sudo.json
│   │   ├── logs.json
│   │   ├── packages.json
│   │   ├── processes.json
│   │   ├── scheduled.json
│   │   ├── security-sudo.json
│   │   ├── security.json
│   │   ├── services.json
│   │   ├── users-sudo.json
│   │   └── users.json
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_categories.py
│   ├── test_cli.py
│   ├── test_compat.py
│   ├── test_config.py
│   ├── test_formatter.py
│   ├── test_live.py
│   ├── test_results.py
│   └── test_status.py
├── .gitignore
├── LICENSE
├── pyproject.toml
└── README.md
```

---

<div align="center">

[![Back](https://img.shields.io/badge/Back-24292f?style=for-the-badge)](README.md) [![⬆ Back to top](https://img.shields.io/badge/⬆_Back_to_top-24292f?style=for-the-badge)](#top)

</div>