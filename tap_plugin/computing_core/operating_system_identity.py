"""The one reserved value in an operating system's key (req-computing-core-operating-system-6).

``version_id`` is os-release ``VERSION_ID`` exactly as reported, and ``""`` means the OS reports none. A writer that
knows the distribution but was not told its version has a third state to record, and neither of those says it:
``""`` would read as "reports none", and ``null`` cannot be in a natural key (a null part is never found again, so
each write would mint a new node). The reserved value says it. os-release allows only lower-case letters, digits,
``.``, ``_``, ``-`` and ``~`` in ``VERSION_ID``, so a value in parentheses can never be a real release.

Pure, so the Django-free SBOM parser and any collector can import it.

Spec: specs/spec-computing-core-v0.md (req-computing-core-operating-system).
"""

from typing import Final

#: ``version_id`` for an operating system whose distribution is known and whose version was not reported to the writer.
#: Distinct from ``""`` (the OS reports none). An SBOM never carries it (req-computing-core-operating-system-7).
OPERATING_SYSTEM_VERSION_UNKNOWN: Final[str] = "(unknown)"
