"""What identifies a package release: its ecosystem, its distribution, its name and its version (req-computing-core-package).

One package name at one version is a different build on each distribution that ships it: Debian's
``openssl 3.0.11-1`` and Ubuntu's are not the same bytes, and an advisory for one does not speak for the
other. So a package's key carries the distribution as ``distro`` (George, Q95, 2026-12-13). This module
holds the rules every writer applies, and imports no Django, so a parser and the model share them.

- ``distro`` for a distribution package type (``apk``, ``alpm``, ``deb``, ``rpm``) is the purl namespace:
  the distribution's ID, lower-cased, with no release in it (``debian``, ``ubuntu``, ``rhel``, ``amzn``).
  The release (``bookworm``, ``22.04``, ``debian-12``) is ``distro_release``, a property and not identity.
- ``distro`` for every other type (a language ecosystem such as ``pypi``, ``npm``, ``maven``, ``golang``)
  is the declared token ``none``, never empty (George, Q95; explicit over silent, Q85c).
- A language package's ``name`` carries its purl namespace as the purl spells it: ``org.example/foo``
  for Maven, ``@scope/foo`` for npm, the module path for Go (George, Q96, 2026-12-13). Two artifacts
  with one name under different groups are two packages.

The vocabulary of ``distro`` is open: computing_core refuses no distribution it has not heard of. Its
conventions are named in the spec (os-release IDs, as Syft and so Anchore write them).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final
from urllib.parse import unquote

#: Purl types whose namespace is the distribution that built the package (purl specification: the
#: ``apk``, ``alpm``, ``deb`` and ``rpm`` namespace is the vendor or distribution). A package of one of
#: these types names its distribution; every other type is a language ecosystem and carries ``none``.
DISTRO_PURL_TYPES: Final[frozenset[str]] = frozenset({"alpm", "apk", "deb", "rpm"})

#: The ``distro`` a package of a language ecosystem carries: a declared answer, never an empty one.
NO_DISTRO: Final[str] = "none"

#: One distribution ID as os-release(5) defines ``ID``: lower-case letters, digits, ``.``, ``_`` and ``-``.
DISTRO_PATTERN: Final[str] = r"^[a-z0-9][a-z0-9._-]*$"
_DISTRO = re.compile(DISTRO_PATTERN)


def distro_problem(ecosystem: str, distro: object) -> str | None:
    """Why ``distro`` cannot stand beside ``ecosystem`` in a package's key, or None when it can."""
    if not isinstance(distro, str) or not distro:
        return "distro is required: a distribution ID, or 'none' for a language ecosystem"
    if ecosystem in DISTRO_PURL_TYPES:
        if distro == NO_DISTRO:
            return f"a {ecosystem} package is built by a distribution, so its distro cannot be 'none'"
        if not _DISTRO.fullmatch(distro):
            return "distro is a distribution ID: lower-case letters, digits, '.', '_' and '-'"
        return None
    if distro != NO_DISTRO:
        return f"a {ecosystem} package belongs to no distribution, so its distro is 'none'"
    return None


@dataclass(frozen=True)
class PurlIdentity:
    """The package identity a purl states, or why it states none (``problem`` non-empty)."""

    distro: str = ""
    name: str = ""
    release: str | None = None
    problem: str = ""


def _segments(purl: str) -> tuple[str, list[str], str, dict[str, str]]:
    """The purl's type, decoded namespace segments, decoded name and decoded qualifiers (keys lower-cased)."""
    body = purl[len("pkg:") :].split("#", 1)[0].lstrip("/")
    head, _, query = body.partition("?")
    # The version follows the last '@' of the last segment; an unencoded npm '@scope' segment is not a version.
    before, slash, last = head.rpartition("/")
    path = before + slash + last.rsplit("@", 1)[0] if "@" in last else head
    parts = [unquote(part) for part in path.split("/") if part]
    qualifiers: dict[str, str] = {}
    for pair in query.split("&") if query else []:
        key, sep, value = pair.partition("=")
        if sep and key:
            qualifiers.setdefault(unquote(key).lower(), unquote(value))
    return (parts[0].lower() if parts else ""), parts[1:-1], (parts[-1] if len(parts) > 1 else ""), qualifiers


def from_purl(purl: str, ecosystem: str, component_name: str, distro_fallback: str = "") -> PurlIdentity:
    """The ``distro``, ``name`` and ``distro_release`` of a package with this purl.

    ``component_name`` is the name the document gives the component; a distribution package keeps it, and
    a language package keeps it unless its purl has a namespace. ``distro_fallback`` is the one
    distribution the document states for the system it describes (its operating-system component), used
    only for a distribution package whose purl names no namespace; with none, the package has no identity.
    """
    if purl[:4].lower() != "pkg:":
        return PurlIdentity(problem="no purl, so no distribution or namespace is stated")
    _, namespace, purl_name, qualifiers = _segments(purl)
    release = qualifiers.get("distro") or None
    if ecosystem in DISTRO_PURL_TYPES:
        # The purl specification gives these types one namespace segment, the distribution. More than one is not a
        # shape this rule can key without dropping part of it, so it is refused, never collapsed onto the first
        # (computing-core-tap#142 review, Codex).
        if len(namespace) > 1:
            return PurlIdentity(problem=f"a {ecosystem} purl whose namespace has more than one segment")
        distro = (namespace[0] if namespace else distro_fallback).lower()
        if not distro:
            return PurlIdentity(
                problem=f"a {ecosystem} purl with no namespace, and the document names no one distribution"
            )
        problem = distro_problem(ecosystem, distro)
        if problem:
            return PurlIdentity(problem=problem)
        return PurlIdentity(distro=distro, name=component_name, release=release)
    name = "/".join([*namespace, purl_name]) if namespace and purl_name else component_name
    return PurlIdentity(distro=NO_DISTRO, name=name, release=release)
