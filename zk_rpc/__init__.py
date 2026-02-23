"""
ZK-RPC Hybrid core package.

This module also includes a small compatibility shim so that
FastAPI + Pydantic 1.x work on newer Python versions (3.13+),
where the internal `typing.ForwardRef._evaluate` signature
changed and breaks Pydantic's forward-ref handling.
"""

import sys

try:
    from typing import ForwardRef  # type: ignore
except Exception:  # pragma: no cover - very unlikely to fail
    ForwardRef = None  # type: ignore


def _patch_forward_ref_for_pydantic() -> None:
    """Patch ForwardRef._evaluate to be compatible with Pydantic 1.x on Python 3.13+."""
    if ForwardRef is None:
        return

    # Only needed on very new Python where the signature changed
    if sys.version_info < (3, 13):
        return

    orig = getattr(ForwardRef, "_evaluate", None)
    if not callable(orig):
        return

    def _patched(self, globalns, localns, recursive_guard=None):
        """
        Wrapper that accepts positional args (as Pydantic 1.x calls it)
        and forwards them to the new CPython implementation that expects
        a keyword-only 'recursive_guard' argument.
        """
        if recursive_guard is None:
            recursive_guard = set()
        return orig(self, globalns, localns, recursive_guard=recursive_guard)

    try:
        setattr(ForwardRef, "_evaluate", _patched)
    except Exception:
        # Best-effort; if we can't patch, just continue and let the
        # original error surface.
        pass


_patch_forward_ref_for_pydantic()


