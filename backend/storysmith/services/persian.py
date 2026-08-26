"""First-class Persian text utilities. Never auto-formalize dialogue."""

from __future__ import annotations

import re

ARABIC_YE = "\u064a"  # ي
PERSIAN_YE = "\u06cc"  # ی
ARABIC_KE = "\u0643"  # ك
PERSIAN_KE = "\u06a9"  # ک
ZWNJ = "\u200c"
HE_YE = "ه\u200cی"
HE_YE_JOINED = "هی"

# Common words that take nim-fasele before some suffixes
_NIM_SUFFIXES = (
    "های",
    "هایی",
    "تر",
    "ترین",
    "ام",
    "ات",
    "اش",
    "مان",
    "تان",
    "شان",
)


def normalize_letters(text: str) -> str:
    if not text:
        return text
    return text.replace(ARABIC_YE, PERSIAN_YE).replace(ARABIC_KE, PERSIAN_KE)


def apply_nim_fasele(text: str) -> str:
    """Insert ZWNJ before common Persian suffixes when missing. Conservative."""
    if not text:
        return text
    out = text
    for suffix in _NIM_SUFFIXES:
        out = re.sub(rf"(?<![\s{ZWNJ}])({suffix})\b", rf"{ZWNJ}\1", out)
    out = out.replace(HE_YE_JOINED, HE_YE)
    return out


def persian_quotes(text: str) -> str:
    if not text:
        return text
    # Convert straight/curly quotes to guillemets when paired.
    def _repl(match: re.Match[str]) -> str:
        inner = match.group(1)
        return f"«{inner}»"

    return re.sub(r'[“"”]([^“"”]+)[“"”]', _repl, text)


def prepare_persian_prose(text: str, *, style: str = "mixed") -> str:
    """Normalize letters and punctuation. Does not rewrite conversational voice."""
    out = normalize_letters(text)
    out = persian_quotes(out)
    if style in {"formal", "mixed"}:
        out = apply_nim_fasele(out)
    return out


def is_rtl_language(code: str | None) -> bool:
    return (code or "").lower() in {"fa", "fa-ir", "persian", "farsi", "ar", "he"}
