# -*- coding: utf-8 -*-
"""Windows Spell Checking API (Win32 COM ISpellChecker) Adapter.

Provides a zero-dependency ctypes COM bridge to Windows' built-in
ISpellCheckerFactory / ISpellChecker API so turkspell-benchmarks can evaluate
Microsoft Windows Yazım Denetleyicisi (tr-TR) alongside Hunspell engines.

On non-Windows platforms, `is_winspell_supported()` returns False and invoking
the spell checker raises a clear RuntimeError.
"""
from __future__ import annotations

import ctypes
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from typing import Dict, List, Optional, Set, Tuple

WINSPELL_PREFIX = "winspell://"
DEFAULT_WINSPELL_LANG = "tr-TR"
WINSPELL_DISPLAY_NAME = "Windows Spell API (tr-TR)"

# Win32 COM constants
_COINIT_APARTMENTTHREADED = 0x2
_CLSCTX_INPROC_SERVER = 0x1
_S_OK = 0
_S_FALSE = 1
_RPC_E_CHANGED_MODE = -2147417850  # 0x80010106 as signed 32-bit HRESULT

# ISpellingError CORRECTIVE_ACTION enum
_CORRECTIVE_ACTION_NONE = 0
_CORRECTIVE_ACTION_GET_SUGGESTIONS = 1
_CORRECTIVE_ACTION_REPLACE = 2
_CORRECTIVE_ACTION_DELETE = 3

_CLSID_SPELL_CHECKER_FACTORY_STR = "{7AB36653-1796-484B-BDFA-E74F1DB7C1DC}"
_IID_ISPELL_CHECKER_FACTORY_STR = "{8E018A9D-2415-4677-BF08-794EA61F94BB}"


def is_winspell_target(dict_base: str) -> bool:
    """Return True if dict_base is a winspell://<lang> sentinel URI."""
    return isinstance(dict_base, str) and dict_base.lower().startswith(WINSPELL_PREFIX)


def parse_winspell_lang(dict_base: str) -> str:
    """Extract BCP-47 language tag from a winspell://<lang> URI."""
    if not is_winspell_target(dict_base):
        return DEFAULT_WINSPELL_LANG
    lang = dict_base[len(WINSPELL_PREFIX):].strip().strip("/")
    return lang or DEFAULT_WINSPELL_LANG


if sys.platform == "win32":
    from ctypes import (
        POINTER,
        WINFUNCTYPE,
        byref,
        c_long,
        c_ubyte,
        c_ulong,
        c_void_p,
        c_wchar_p,
        wintypes,
    )

    class _GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", c_ubyte * 8),
        ]

    _ole32 = ctypes.windll.ole32
    _ole32.CoInitializeEx.argtypes = [c_void_p, wintypes.DWORD]
    _ole32.CoInitializeEx.restype = c_long
    _ole32.CoUninitialize.argtypes = []
    _ole32.CoUninitialize.restype = None
    _ole32.CLSIDFromString.argtypes = [c_wchar_p, POINTER(_GUID)]
    _ole32.CLSIDFromString.restype = c_long
    _ole32.CoCreateInstance.argtypes = [
        POINTER(_GUID),
        c_void_p,
        wintypes.DWORD,
        POINTER(_GUID),
        POINTER(c_void_p),
    ]
    _ole32.CoCreateInstance.restype = c_long
    _ole32.CoTaskMemFree.argtypes = [c_void_p]
    _ole32.CoTaskMemFree.restype = None

    def _guid_from_str(guid_str: str) -> _GUID:
        g = _GUID()
        hr = _ole32.CLSIDFromString(guid_str, byref(g))
        if hr < 0:
            raise OSError(f"CLSIDFromString failed for {guid_str}: HRESULT {hr:#010x}")
        return g

    _CLSID_SPELL_CHECKER_FACTORY = _guid_from_str(_CLSID_SPELL_CHECKER_FACTORY_STR)
    _IID_ISPELL_CHECKER_FACTORY = _guid_from_str(_IID_ISPELL_CHECKER_FACTORY_STR)

    # COM vtable call types
    _FN_RELEASE = WINFUNCTYPE(c_ulong, c_void_p)
    _FN_IS_SUPPORTED = WINFUNCTYPE(c_long, c_void_p, c_wchar_p, POINTER(wintypes.BOOL))
    _FN_CREATE_SPELL_CHECKER = WINFUNCTYPE(c_long, c_void_p, c_wchar_p, POINTER(c_void_p))
    _FN_CHECK = WINFUNCTYPE(c_long, c_void_p, c_wchar_p, POINTER(c_void_p))
    _FN_SUGGEST = WINFUNCTYPE(c_long, c_void_p, c_wchar_p, POINTER(c_void_p))
    _FN_ENUM_ERROR_NEXT = WINFUNCTYPE(c_long, c_void_p, POINTER(c_void_p))
    _FN_ERROR_GET_ULONG = WINFUNCTYPE(c_long, c_void_p, POINTER(c_ulong))
    _FN_ERROR_GET_LPWSTR = WINFUNCTYPE(c_long, c_void_p, POINTER(c_void_p))
    _FN_ENUM_STR_NEXT = WINFUNCTYPE(c_long, c_void_p, c_ulong, POINTER(c_void_p), POINTER(c_ulong))

    def _vtable(com_ptr: c_void_p):
        return ctypes.cast(ctypes.cast(com_ptr, POINTER(c_void_p))[0], POINTER(c_void_p))

    def _release(com_ptr: Optional[c_void_p]) -> None:
        if com_ptr and com_ptr.value:
            vt = _vtable(com_ptr)
            _FN_RELEASE(vt[2])(com_ptr)

    def _read_and_free_bstr_or_cotask_wstr(ptr: c_void_p) -> str:
        if not ptr or not ptr.value:
            return ""
        try:
            return ctypes.wstring_at(ptr.value)
        finally:
            _ole32.CoTaskMemFree(ptr)


class _WinSpellCheckerSession:
    """Thread-local STA COM session holding an ISpellChecker instance."""

    def __init__(self, lang: str = DEFAULT_WINSPELL_LANG):
        self.lang = lang
        self._should_uninit = False
        self._factory: Optional[c_void_p] = None
        self._checker: Optional[c_void_p] = None
        self._fn_check = None
        self._fn_suggest = None

    def __enter__(self) -> "_WinSpellCheckerSession":
        if sys.platform != "win32":
            raise RuntimeError("Windows Spell Checking API is only available on Windows.")

        hr_init = _ole32.CoInitializeEx(None, _COINIT_APARTMENTTHREADED)
        if hr_init in (_S_OK, _S_FALSE):
            self._should_uninit = True
        elif hr_init == _RPC_E_CHANGED_MODE:
            self._should_uninit = False
        else:
            raise OSError(f"CoInitializeEx failed: HRESULT {hr_init & 0xFFFFFFFF:#010x}")

        try:
            factory = c_void_p()
            hr = _ole32.CoCreateInstance(
                byref(_CLSID_SPELL_CHECKER_FACTORY),
                None,
                _CLSCTX_INPROC_SERVER,
                byref(_IID_ISPELL_CHECKER_FACTORY),
                byref(factory),
            )
            if hr < 0 or not factory.value:
                raise OSError(
                    f"CoCreateInstance(SpellCheckerFactory) failed: HRESULT {hr & 0xFFFFFFFF:#010x}"
                )
            self._factory = factory

            fv = _vtable(factory)
            supported = wintypes.BOOL(False)
            hr_sup = _FN_IS_SUPPORTED(fv[4])(factory, self.lang, byref(supported))
            if hr_sup < 0 or not supported.value:
                raise RuntimeError(
                    f"Windows Spell Checking API does not support language '{self.lang}'."
                )

            checker = c_void_p()
            hr_chk = _FN_CREATE_SPELL_CHECKER(fv[5])(factory, self.lang, byref(checker))
            if hr_chk < 0 or not checker.value:
                raise OSError(
                    f"CreateSpellChecker('{self.lang}') failed: HRESULT {hr_chk & 0xFFFFFFFF:#010x}"
                )
            self._checker = checker

            cv = _vtable(checker)
            self._fn_check = _FN_CHECK(cv[4])
            self._fn_suggest = _FN_SUGGEST(cv[5])
            return self
        except Exception:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._checker is not None:
            _release(self._checker)
            self._checker = None
        if self._factory is not None:
            _release(self._factory)
            self._factory = None
        self._fn_check = None
        self._fn_suggest = None
        if self._should_uninit:
            _ole32.CoUninitialize()
            self._should_uninit = False

    def get_errors(self, text: str) -> List[Tuple[int, int, int, str]]:
        """Return list of (start_index, length, corrective_action, replacement) for text."""
        errs_ptr = c_void_p()
        hr = self._fn_check(self._checker, text, byref(errs_ptr))
        if hr < 0 or not errs_ptr.value:
            return []

        results: List[Tuple[int, int, int, str]] = []
        try:
            erv = _vtable(errs_ptr)
            err_next = _FN_ENUM_ERROR_NEXT(erv[3])
            while True:
                ep = c_void_p()
                if err_next(errs_ptr, byref(ep)) != _S_OK or not ep.value:
                    break
                try:
                    ev = _vtable(ep)
                    si = c_ulong(0)
                    ln = c_ulong(0)
                    act = c_ulong(0)
                    rep_ptr = c_void_p()
                    _FN_ERROR_GET_ULONG(ev[3])(ep, byref(si))
                    _FN_ERROR_GET_ULONG(ev[4])(ep, byref(ln))
                    _FN_ERROR_GET_ULONG(ev[5])(ep, byref(act))
                    _FN_ERROR_GET_LPWSTR(ev[6])(ep, byref(rep_ptr))
                    rep = _read_and_free_bstr_or_cotask_wstr(rep_ptr)
                    results.append((int(si.value), int(ln.value), int(act.value), rep))
                finally:
                    _release(ep)
        finally:
            _release(errs_ptr)
        return results

    def has_error(self, text: str) -> bool:
        """Return True if ISpellChecker::Check flags any actionable error on text."""
        errs_ptr = c_void_p()
        hr = self._fn_check(self._checker, text, byref(errs_ptr))
        if hr < 0 or not errs_ptr.value:
            return False

        try:
            erv = _vtable(errs_ptr)
            err_next = _FN_ENUM_ERROR_NEXT(erv[3])
            while True:
                ep = c_void_p()
                if err_next(errs_ptr, byref(ep)) != _S_OK or not ep.value:
                    break
                try:
                    ev = _vtable(ep)
                    act = c_ulong(0)
                    _FN_ERROR_GET_ULONG(ev[5])(ep, byref(act))
                    if act.value != _CORRECTIVE_ACTION_NONE:
                        return True
                finally:
                    _release(ep)
            return False
        finally:
            _release(errs_ptr)

    def _raw_suggest(self, word: str) -> List[str]:
        """Call ISpellChecker::Suggest on a single word/token."""
        sug_enum = c_void_p()
        hr = self._fn_suggest(self._checker, word, byref(sug_enum))
        if hr < 0 or not sug_enum.value:
            return []

        sugs: List[str] = []
        try:
            sev = _vtable(sug_enum)
            s_next = _FN_ENUM_STR_NEXT(sev[3])
            while True:
                str_ptr = c_void_p()
                fetched = c_ulong(0)
                if s_next(sug_enum, 1, byref(str_ptr), byref(fetched)) != _S_OK or fetched.value == 0:
                    break
                s = _read_and_free_bstr_or_cotask_wstr(str_ptr)
                if s:
                    sugs.append(s)
        finally:
            _release(sug_enum)
        return sugs

    def suggest(self, text: str) -> List[str]:
        """Return ranked correction suggestions for text, honoring Replace and multi-word spans."""
        actionable = [err for err in self.get_errors(text) if err[2] != _CORRECTIVE_ACTION_NONE]
        if not actionable:
            return []

        suggestions: List[str] = []
        seen: Set[str] = set()

        def _add(cand: str) -> None:
            if cand and cand not in seen:
                seen.add(cand)
                suggestions.append(cand)

        # Prepend explicit CORRECTIVE_ACTION_REPLACE replacements
        for start, length, action, replacement in actionable:
            if action == _CORRECTIVE_ACTION_REPLACE and replacement:
                _add(text[:start] + replacement + text[start + length:])

        # ISpellChecker::Suggest only inspects the first token of multi-word text.
        # If there is a single misspelled span inside a multi-word input, suggest for
        # that span and splice candidates back into the surrounding phrase.
        if " " in text and len(actionable) == 1:
            start, length, _, _ = actionable[0]
            if start > 0 or length < len(text):
                bad_span = text[start:start + length]
                for cand in self._raw_suggest(bad_span):
                    _add(text[:start] + cand + text[start + length:])
                return suggestions

        for cand in self._raw_suggest(text):
            _add(cand)
        return suggestions


@lru_cache(maxsize=8)
def is_winspell_supported(lang: str = DEFAULT_WINSPELL_LANG) -> bool:
    """Return True if running on Windows and ISpellChecker supports `lang`."""
    if sys.platform != "win32":
        return False

    should_uninit = False
    factory = c_void_p()
    try:
        hr_init = _ole32.CoInitializeEx(None, _COINIT_APARTMENTTHREADED)
        if hr_init in (_S_OK, _S_FALSE):
            should_uninit = True
        elif hr_init != _RPC_E_CHANGED_MODE:
            return False

        hr = _ole32.CoCreateInstance(
            byref(_CLSID_SPELL_CHECKER_FACTORY),
            None,
            _CLSCTX_INPROC_SERVER,
            byref(_IID_ISPELL_CHECKER_FACTORY),
            byref(factory),
        )
        if hr < 0 or not factory.value:
            return False

        fv = _vtable(factory)
        supported = wintypes.BOOL(False)
        hr_sup = _FN_IS_SUPPORTED(fv[4])(factory, lang, byref(supported))
        return hr_sup >= 0 and bool(supported.value)
    except (OSError, AttributeError):
        return False
    finally:
        if factory.value:
            _release(factory)
        if should_uninit:
            _ole32.CoUninitialize()


def _check_chunk_worker(words: List[str], lang: str) -> Set[str]:
    flagged: Set[str] = set()
    with _WinSpellCheckerSession(lang) as session:
        for w in words:
            if session.has_error(w):
                flagged.add(w)
    return flagged


def _suggest_chunk_worker(words: List[str], lang: str) -> Dict[str, List[str]]:
    res: Dict[str, List[str]] = {}
    with _WinSpellCheckerSession(lang) as session:
        for w in words:
            res[w] = session.suggest(w)
    return res


def run_winspell_check(
    words: List[str],
    lang: str = DEFAULT_WINSPELL_LANG,
    max_workers: Optional[int] = None,
) -> Set[str]:
    """Check words using Windows Spell Checking API; return set of flagged words."""
    if not words:
        return set()
    if sys.platform != "win32":
        raise RuntimeError("Windows Spell Checking API is only available on Windows.")

    unique_words = list(set(words))
    if max_workers == 1 or len(unique_words) <= 1000:
        return _check_chunk_worker(unique_words, lang)

    if max_workers is None:
        cpu_cnt = os.cpu_count() or 4
        max_workers = max(2, min(4, cpu_cnt // 2 if cpu_cnt >= 4 else cpu_cnt))

    chunk_size = max(1, (len(unique_words) + max_workers - 1) // max_workers)
    chunks = [unique_words[i:i + chunk_size] for i in range(0, len(unique_words), chunk_size)]

    flagged: Set[str] = set()
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(_check_chunk_worker, chunk, lang) for chunk in chunks]
        for fut in futures:
            flagged.update(fut.result())
    return flagged


def run_winspell_suggest(
    words: List[str],
    lang: str = DEFAULT_WINSPELL_LANG,
    chunk_size: int = 100,
    max_workers: Optional[int] = None,
) -> Dict[str, List[str]]:
    """Generate correction suggestions via Windows Spell Checking API."""
    if not words:
        return {}
    if sys.platform != "win32":
        raise RuntimeError("Windows Spell Checking API is only available on Windows.")

    unique_words = list(dict.fromkeys(words))
    if max_workers == 1 or len(unique_words) <= chunk_size:
        return _suggest_chunk_worker(unique_words, lang)

    if max_workers is None:
        cpu_cnt = os.cpu_count() or 4
        max_workers = max(2, min(8, cpu_cnt // 2 if cpu_cnt >= 4 else cpu_cnt))

    chunks = [unique_words[i:i + chunk_size] for i in range(0, len(unique_words), chunk_size)]
    combined: Dict[str, List[str]] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(_suggest_chunk_worker, chunk, lang) for chunk in chunks]
        for fut in futures:
            combined.update(fut.result())
    return combined
