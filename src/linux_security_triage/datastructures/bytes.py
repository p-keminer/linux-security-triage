# Strict UTF-8 decoding cannot produce a surrogate code point.
DECODING_ERROR = "\udcff"

UNAVAILABLE = [
    b"no such file or directory",
    b"command not found",
    b"could not be found",
    b"no such service",
    b"no such process",
    b"filesystem is not mounted",
]

DENIED = [
    b"permission denied",
    b"operation not permitted",
    b"password is required",
    b"authorization failed.",
]

CRON_SUCCESS = b"no crontab for "
