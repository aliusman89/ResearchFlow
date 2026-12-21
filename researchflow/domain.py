"""Immutable boundary data and thread-safe abstractions for the real agent."""
from __future__ import annotations

from dataclasses import dataclass, fields
from threading import RLock
from typing import Iterable
from urllib.parse import urlsplit


def valid_source(value: object) -> bool:
    """Return whether value is a structurally valid HTTP(S) URL; no claim of truth."""
    if not isinstance(value, str) or not value or any(c.isspace() for c in value):
        return False
    try:
        parsed = urlsplit(value)
        return parsed.scheme in {"http", "https"} and bool(parsed.hostname)
    except ValueError:
        return False


@dataclass(frozen=True, slots=True)
class Telemetry:
    """Immutable actual workflow state. Counts are nonnegative; flags are bool."""
    sources_count: int = 0
    research_attempts: int = 0
    research_angles: int = 0
    needs_clarification: bool = False
    research_sufficient: bool = True
    tool_failed: bool = False
    search_results_empty: bool = False
    source_valid: bool = True
    human_approved: bool = True
    report_ready: bool = False

    def __post_init__(self) -> None:
        """Reject non-integer counts, negative values or non-Boolean flags."""
        for f in fields(self):
            value = getattr(self, f.name)
            if f.name in {"sources_count", "research_attempts", "research_angles"}:
                if type(value) is not int or value < 0:
                    raise ValueError(f"Invalid count: {f.name}")
            elif type(value) is not bool:
                raise ValueError(f"Invalid flag: {f.name}")

    def value(self, field: str) -> int | bool:
        """Requires a known telemetry name; returns its typed immutable value."""
        if field not in {f.name for f in fields(self)}:
            raise ValueError("Unknown field")
        value: int | bool = getattr(self, field)
        return value


@dataclass(frozen=True, slots=True)
class Topic:
    """AF: named rooted topic tree. RI: nonblank name, immutable finite child trees."""
    name: str
    children: tuple[Topic, ...] = ()

    def __post_init__(self) -> None:
        """Take a defensive snapshot; reject invalid nodes."""
        object.__setattr__(self, "children", tuple(self.children))
        if not self._check_rep():
            raise ValueError("Invalid topic")

    def _check_rep(self) -> bool:
        return bool(isinstance(self.name, str) and self.name.strip()
                    and all(isinstance(child, Topic) for child in self.children))

    def route(self, target: str) -> tuple[str, ...]:
        """Requires nonblank target; return first DFS path, else empty; no mutation."""
        assert self._check_rep()
        if not isinstance(target, str) or not target.strip():
            raise ValueError("Invalid target")
        result: tuple[str, ...] = ()
        if self.name == target:
            result = (self.name,)
        else:
            for child in self.children:
                path = child.route(target)
                if path:
                    result = (self.name, *path)
                    break
        assert self._check_rep()
        return result


class EvidenceLedger:
    """AF: ordered unique evidence URLs and angle summaries.
    RI: valid unique URLs, nonblank summaries and investigated angles; all shared
    representation protected by one RLock. Public snapshots are tuples.
    """

    def __init__(self) -> None:
        """Create an empty ledger."""
        self._lock = RLock()
        self._sources: dict[str, None] = {}
        self._summaries: list[str] = []
        self._angles: list[str] = []
        assert self._check_rep()

    def _check_rep(self) -> bool:
        return (all(valid_source(s) for s in self._sources)
                and all(isinstance(s, str) and s.strip() for s in self._summaries)
                and all(isinstance(a, str) and a.strip() for a in self._angles))

    def add(self, summary: str, sources: Iterable[str], angles: Iterable[str]) -> None:
        """Requires nonblank summary/angles, valid URLs; atomically append evidence.
        Invalid input raises ValueError before mutation. Duplicates remain unique.
        """
        if isinstance(sources, (str, bytes)) or isinstance(angles, (str, bytes)):
            raise ValueError("Collections must not be scalar strings")
        source_values, angle_values = tuple(sources), tuple(angles)
        if not isinstance(summary, str) or not summary.strip():
            raise ValueError("Empty summary")
        if not all(valid_source(s) for s in source_values) or not all(
            isinstance(a, str) and a.strip() for a in angle_values
        ):
            raise ValueError("Invalid source or angle")
        with self._lock:
            assert self._check_rep()
            self._sources.update(dict.fromkeys(source_values))
            self._summaries.append(summary)
            self._angles.extend(angle_values)
            assert self._check_rep()

    def snapshot(self) -> tuple[str, tuple[str, ...], tuple[str, ...]]:
        """Return an immutable, coherent view of summary, sources and angles."""
        with self._lock:
            assert self._check_rep()
            result = ("\n\n".join(self._summaries), tuple(self._sources), tuple(self._angles))
            assert self._check_rep()
            return result
