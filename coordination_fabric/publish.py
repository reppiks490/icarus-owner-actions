"""Verify that a compiled coordination board actually landed on the remote.

The scheduled maintenance job ended at ``git push origin HEAD:main && exit 0``.
Two things were never checked, and their absence is why the published board sat
at ``2026-12-06T13:35:23Z`` for hours while every run reported success:

* Nothing compared the board on ``origin/main`` with the board the job had just
  compiled. A push that changed nothing, or a fetch that read a stale remote
  ref, was indistinguishable from a publication.
* Nothing asserted that the published board was recent. The schedule assumes a
  five-minute cron that this repository does not receive: measured over sixteen
  consecutive days the ``schedule`` event fired two to four times a day, so a
  board can legitimately be hours old while the timer is the only thing meant
  to refresh it.

This module closes both holes with one fail-closed check, and the workflow runs
it after every compile so a publication that did not happen fails the job
instead of passing quietly.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

BOARD_PATH = "coordination/index.json"


def board_stamp(value: Any) -> datetime:
    """Parse a board's ``generated_at_utc``, refusing naive timestamps."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("generated_at_utc must be a non-empty ISO-8601 timestamp")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        raise ValueError("generated_at_utc must carry an explicit UTC offset")
    return parsed.astimezone(timezone.utc)


def _stamp_text(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _board_digest(board: dict[str, Any]) -> str:
    """A canonical digest of a board's whole content, not only its timestamp."""
    canonical = json.dumps(board, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def read_compiled_board(root: Path | str) -> dict[str, Any]:
    """Read the board the job just compiled, from the working tree."""
    path = Path(root) / BOARD_PATH
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"cannot read the compiled {BOARD_PATH}: {exc}") from exc
    if not isinstance(value, dict):
        raise RuntimeError(f"compiled {BOARD_PATH} must be a JSON object")
    return value


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True,
    ).stdout


def read_published_board(root: Path | str, ref: str = "origin/main") -> dict[str, Any]:
    """Read ``coordination/index.json`` as it exists at ``ref``."""
    root = Path(root)
    try:
        text = _git(root, "show", f"{ref}:{BOARD_PATH}")
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or "").strip().splitlines()
        raise RuntimeError(
            f"cannot read {BOARD_PATH} at {ref}: {detail[-1] if detail else 'git show failed'}"
        ) from exc
    return json.loads(text)


def verify_published(
    root: Path | str,
    compiled_stamp: datetime,
    *,
    ref: str = "origin/main",
    max_age_minutes: int = 30,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Fail closed when the published board is not the one just compiled, or is stale."""
    compiled = compiled_stamp.astimezone(timezone.utc)
    current = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    try:
        published = read_published_board(root, ref)
    except RuntimeError as exc:
        return {
            "ok": False,
            "reason": str(exc),
            "compiled_stamp": _stamp_text(compiled),
            "published_stamp": None,
            "age_minutes": None,
        }

    published_at = board_stamp(published.get("generated_at_utc"))
    age_minutes = (current - published_at).total_seconds() / 60.0
    try:
        compiled_board = read_compiled_board(root)
    except RuntimeError as exc:
        return {
            "ok": False,
            "reason": str(exc),
            "compiled_stamp": _stamp_text(compiled),
            "published_stamp": _stamp_text(published_at),
            "age_minutes": round(age_minutes, 2),
        }
    # A timestamp match is not a publication: a board that kept the stamp and
    # lost its rows used to report "matches the compiled board". Compare the
    # whole content, canonically, so only a byte-equal board passes.
    compiled_digest = _board_digest(compiled_board)
    published_digest = _board_digest(published)
    if published_at != compiled:
        ok, reason = False, (
            f"compiled board {_stamp_text(compiled)} did not land; "
            f"{ref} still carries {_stamp_text(published_at)}"
        )
    elif published_digest != compiled_digest:
        ok, reason = False, (
            f"compiled board did not land: {ref} carries a board with the same timestamp "
            f"{_stamp_text(published_at)} but different content "
            f"(published sha256 {published_digest[:12]}, compiled {compiled_digest[:12]})"
        )
    elif age_minutes < 0:
        ok, reason = False, "published board timestamp is in the future"
    elif age_minutes > max_age_minutes:
        ok, reason = False, (
            f"published board is stale by {age_minutes:.0f} min "
            f"(limit {max_age_minutes}): {_stamp_text(published_at)}"
        )
    else:
        ok, reason = True, "published board matches the compiled board"
    return {
        "ok": ok,
        "reason": reason,
        "compiled_stamp": _stamp_text(compiled),
        "published_stamp": _stamp_text(published_at),
        "age_minutes": round(age_minutes, 2),
        "published_digest": published_digest,
        "compiled_digest": compiled_digest,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="verify the published coordination board")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--ref", default="origin/main")
    parser.add_argument("--max-age-minutes", type=int, default=30)
    parser.add_argument("--no-fetch", action="store_true",
                        help="compare against the existing remote-tracking ref")
    args = parser.parse_args(argv)

    if not args.no_fetch:
        try:
            _git(args.root, "fetch", "--quiet", "origin", "main")
        except subprocess.CalledProcessError as exc:
            detail = (exc.stderr or "").strip().splitlines()
            # A failed fetch used to be a warning, so the gate compared against
            # whatever origin/main happened to be in the local clone and could
            # report "matches the compiled board" without reading the remote.
            print(json.dumps({
                "ok": False,
                "reason": (
                    "cannot refresh origin/main, so the published board was not read: "
                    f"{detail[-1] if detail else 'git fetch failed'}; "
                    "pass --no-fetch to compare the existing remote-tracking ref deliberately"
                ),
            }, sort_keys=True))
            return 1

    compiled = board_stamp(json.loads(
        (args.root / BOARD_PATH).read_text(encoding="utf-8")
    ).get("generated_at_utc"))
    result = verify_published(args.root, compiled, ref=args.ref,
                              max_age_minutes=args.max_age_minutes)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
