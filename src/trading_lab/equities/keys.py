"""Alpaca paper keys for lab-v2 (card 59 E2), read from the macOS Keychain at call time.

The values are never cached, printed, logged, returned by repr/str, pickled or put into exception text.
William stores them himself with the clipboard command (AGENTS.md, 2026-11-24); agents never read them.
Tests inject a fake reader; the real reader runs `security find-generic-password -s <service> -w`.
"""
import json
import subprocess

from .contract import KEY_SERVICES

KEY_ID_SERVICE, SECRET_SERVICE = KEY_SERVICES
SECURITY = "/usr/bin/security"
PAPER_KEY_PREFIX = "PK"  # K: Alpaca paper key ids start with PK, live ones with AK; check at E11
STORE_COMMAND = 'security add-generic-password -U -a "$USER" -s <service> -w "$(pbpaste)" && pbcopy </dev/null'
UNLOCK_COMMAND = "security unlock-keychain ~/Library/Keychains/login.keychain-db"
REDACTED = "<redacted>"


class KeychainError(RuntimeError):
    pass


class KeyMissing(KeychainError):
    pass


class KeychainLocked(KeychainError):
    pass


class KeyInvalid(KeychainError):
    pass


class _RedactedHeaders(dict):
    """Auth headers whose repr/str never show the values (e.g. in a traceback with locals)."""

    def __repr__(self):
        return "{" + ", ".join(f"{k!r}: {REDACTED!r}" for k in self) + "}"

    __str__ = __repr__

    def __reduce__(self):
        raise TypeError("Auth headers cannot be pickled")


class PaperKeys:
    __slots__ = ("_key_id", "_secret")

    def __init__(self, key_id, secret):
        self._key_id = key_id
        self._secret = secret

    def __repr__(self):
        return f"PaperKeys(key_id={REDACTED}, secret={REDACTED})"

    __str__ = __repr__

    def __format__(self, spec):
        return repr(self)

    def __reduce__(self):
        raise TypeError("PaperKeys cannot be pickled or copied")

    def headers(self):
        return _RedactedHeaders({"APCA-API-KEY-ID": self._key_id, "APCA-API-SECRET-KEY": self._secret})

    def scrub(self, text):
        text = str(text)
        for value in (self._secret, self._key_id):
            text = text.replace(value, REDACTED)
        return text

    def echoed_in(self, data):
        """True when response bytes contain either credential, literally or in any decoded JSON string or key
        (an escaped echo such as \\u0050K... decodes to the key; review #11, re-review Minor 1). Such a body is
        never stored."""
        data = bytes(data)
        values = (self._secret, self._key_id)
        if any(v.encode() in data for v in values):
            return True
        try:
            stack = [json.loads(data)]
        except (ValueError, UnicodeDecodeError):
            return False
        while stack:
            x = stack.pop()
            if isinstance(x, str):
                if any(v in x for v in values):
                    return True
            elif isinstance(x, dict):
                stack.extend(x.keys())
                stack.extend(x.values())
            elif isinstance(x, list):
                stack.extend(x)
        return False


def keychain_reader(service):
    """Raw `security -w` output for one service. Errors are classified; no output is ever echoed."""
    try:
        proc = subprocess.run([SECURITY, "find-generic-password", "-s", service, "-w"],
                              capture_output=True, text=True, timeout=15, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise KeychainError(f"Could not run security for {service}: {type(exc).__name__}") from None
    if proc.returncode == 0:
        return proc.stdout
    err = proc.stderr or ""
    if "could not be found" in err:
        raise KeyMissing(f"Keychain item {service} not found; William stores it with: {STORE_COMMAND}")
    if "User interaction is not allowed" in err or "locked" in err.lower():
        raise KeychainLocked(f"Login keychain is locked; William runs in his own terminal: {UNLOCK_COMMAND}")
    raise KeychainError(f"security exited with code {proc.returncode} for {service}")


def _clean(value, service):
    if not isinstance(value, str):
        raise KeyInvalid(f"Keychain reader returned a non-string for {service}")
    v = value.rstrip("\r\n")
    if not v or any(ch.isspace() or not ch.isprintable() for ch in v):
        raise KeyInvalid(f"Keychain item {service} is empty or contains whitespace")
    if len(v) == 128:
        raise KeyInvalid(f"Keychain item {service} is exactly 128 characters (likely truncated by the interactive "
                         f"prompt); re-store it with: {STORE_COMMAND}")
    return v


def read_paper_keys(reader=None):
    """Read both items now (no caching). Refuses a key id that does not carry the paper prefix."""
    reader = reader or keychain_reader
    key_id = _clean(reader(KEY_ID_SERVICE), KEY_ID_SERVICE)
    secret = _clean(reader(SECRET_SERVICE), SECRET_SERVICE)
    if not key_id.startswith(PAPER_KEY_PREFIX):
        raise KeyInvalid(f"Keychain item {KEY_ID_SERVICE} is not an Alpaca paper key id (expected prefix "
                         f"{PAPER_KEY_PREFIX}); live keys are refused")
    return PaperKeys(key_id, secret)
