"""Protect the Gemini API key at rest.

On Windows this uses DPAPI (CryptProtectData), which encrypts the key for the
current Windows user account. The settings file then holds only the encrypted
blob, never the plain key. On other platforms protect() returns None and the
caller decides what to do (the app keeps the old behaviour and says so).
"""
import base64, os, sys

def available():
    return sys.platform.startswith("win")

class _Blob:
    pass

def _crypt(data: bytes, protect: bool):
    import ctypes
    from ctypes import wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(data, len(data))
    blob_in = DATA_BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    blob_out = DATA_BLOB()
    fn = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    ok = fn(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out))
    if not ok:
        raise OSError("Windows DPAPI call failed")
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData)
    finally:
        kernel32.LocalFree(blob_out.pbData)

def protect(secret: str):
    """Return a base64 DPAPI blob for secret, or None when unavailable."""
    if not secret or not available():
        return None
    try:
        return base64.b64encode(_crypt(secret.encode("utf-8"), True)).decode("ascii")
    except Exception:
        return None

def unprotect(blob: str):
    """Return the secret for a DPAPI blob, or '' when it cannot be read."""
    if not blob or not available():
        return ""
    try:
        return _crypt(base64.b64decode(blob.encode("ascii")), False).decode("utf-8")
    except Exception:
        return ""
