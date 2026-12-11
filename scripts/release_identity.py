"""Shared version identity for engineering validation and deterministic reference models, not host execution."""
from datetime import date
import re


def version_key(value: str) -> tuple[int, int, int, int]:
    """Parse the release contract's YYYY-MM-DD.N format with a real calendar date."""
    if not isinstance(value, str) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\.(?:0|[1-9][0-9]*)", value) is None:
        raise ValueError("invalid Production version identity")
    stamp, sequence = value.rsplit(".", 1)
    parsed = date.fromisoformat(stamp)
    return parsed.year, parsed.month, parsed.day, int(sequence)


def valid_commit_sha(value: object) -> bool:
    """Exact immutable Git identity, with no coercion of untrusted values."""
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def exact_identity_conflicts(left_version: str, left_sha: str, right_version: str, right_sha: str) -> bool:
    """For validated exact pairs, equality of either component requires equality of both."""
    return (left_version == right_version) != (left_sha == right_sha)
