"""Multilingual source-code translator for Infinite Language.

Translates keywords and built-in function names between ANY two supported
language packs while preserving indentation, spacing, comments, strings,
and variable names verbatim!
"""

import unicodedata
from typing import Dict, Optional, Set

from .i18n import LanguageRegistry


def _is_ident_start(ch: str) -> bool:
    return ch == "_" or unicodedata.category(ch).startswith("L")


def _is_ident_cont(ch: str) -> bool:
    if ch == "_":
        return True
    cat = unicodedata.category(ch)
    return cat.startswith("L") or cat.startswith("M") or cat in ("Nd", "Nl")


def _build_reverse_maps(registry: LanguageRegistry, target_lang: str):
    """Return (keyword_token -> target_word, canonical_builtin -> target_alias)."""
    target_pack = registry.packs.get(target_lang.lower())
    if not target_pack:
        raise ValueError(f"Unknown target language: {target_lang}")

    target_kw: Dict[str, str] = {}
    for word, tok_name in target_pack.get("keywords", {}).items():
        if tok_name not in target_kw:
            target_kw[tok_name] = word

    target_bi: Dict[str, str] = {}
    for alias, canonical in target_pack.get("builtins", {}).items():
        if canonical not in target_bi:
            target_bi[canonical] = alias

    # Fallback to English for any keyword/builtin missing in target pack
    en_pack = registry.packs.get("en", {})
    for word, tok_name in en_pack.get("keywords", {}).items():
        target_kw.setdefault(tok_name, word)
    for alias, canonical in en_pack.get("builtins", {}).items():
        target_bi.setdefault(canonical, alias)

    return target_kw, target_bi


def translate_source(
    source: str,
    target_lang: str,
    source_langs: Optional[Set[str]] = None,
) -> str:
    """Translate Infinite Language code into `target_lang`."""
    registry = LanguageRegistry()
    kw_map, builtin_aliases = registry.build_tables(source_langs)
    # Include canonical English builtins in alias lookup
    en_builtins = {k: v for k, v in registry.packs.get("en", {}).get("builtins", {}).items()}
    all_builtin_aliases = {**en_builtins, **builtin_aliases}

    target_kw, target_bi = _build_reverse_maps(registry, target_lang)

    out = []
    i = 0
    n = len(source)
    while i < n:
        ch = source[i]

        # Preserve comments
        if ch == "#":
            j = i
            while j < n and source[j] != "\n":
                j += 1
            out.append(source[i:j])
            i = j
            continue

        # Preserve string literals (including triple-quoted and f-strings)
        if ch in ('"', "'") or (ch in ("f", "F") and i + 1 < n and source[i + 1] in ('"', "'")):
            start = i
            if ch in ("f", "F"):
                i += 1
            quote = source[i]
            triple = i + 2 < n and source[i + 1] == quote and source[i + 2] == quote
            i += 3 if triple else 1
            while i < n:
                if source[i] == "\\" and i + 1 < n:
                    i += 2
                    continue
                if triple:
                    if source[i : i + 3] == quote * 3:
                        i += 3
                        break
                elif source[i] == quote:
                    i += 1
                    break
                i += 1
            out.append(source[start:i])
            continue

        # Translate identifiers that match a known keyword or built-in
        if _is_ident_start(ch):
            j = i
            while j < n and _is_ident_cont(source[j]):
                j += 1
            word = source[i:j]

            # Don't translate attribute names after '.'
            prev_nonspace = i - 1
            while prev_nonspace >= 0 and source[prev_nonspace] in (" ", "\t"):
                prev_nonspace -= 1
            is_attr = prev_nonspace >= 0 and source[prev_nonspace] == "."

            if not is_attr:
                if word in kw_map:
                    tok_name = kw_map[word].name
                    out.append(target_kw.get(tok_name, word))
                elif word in all_builtin_aliases:
                    canonical = all_builtin_aliases[word]
                    out.append(target_bi.get(canonical, word))
                else:
                    out.append(word)
            else:
                out.append(word)
            i = j
            continue

        out.append(ch)
        i += 1

    return "".join(out)
