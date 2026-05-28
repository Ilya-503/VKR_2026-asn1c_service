import ctypes
import json
from pathlib import Path
from typing import Any, List, Optional, Union


class ASN1BridgeError(RuntimeError):
    pass


_LIB: Optional[ctypes.CDLL] = None
DEFAULT_TYPE = "MyModule.Message"


def _default_lib_path() -> Path:
    return Path(__file__).resolve().parents[2] / "build" / "libasn1_bridge.so"


def load_library(path: Optional[Union[str, Path]] = None) -> None:
    global _LIB

    lib_path = Path(path) if path is not None else _default_lib_path()
    if not lib_path.exists():
        raise ASN1BridgeError(f"Library not found: {lib_path}")

    lib = ctypes.CDLL(str(lib_path))
    lib.asn1_json_to_der.argtypes = [
        ctypes.c_char_p,
        ctypes.c_char_p,
        ctypes.POINTER(ctypes.c_void_p),
        ctypes.POINTER(ctypes.c_size_t),
        ctypes.POINTER(ctypes.c_char_p),
    ]
    lib.asn1_json_to_der.restype = ctypes.c_int

    lib.asn1_der_to_json.argtypes = [
        ctypes.c_char_p,
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_char_p),
        ctypes.POINTER(ctypes.c_char_p),
    ]
    lib.asn1_der_to_json.restype = ctypes.c_int

    lib.asn1_list_supported_types.argtypes = [
        ctypes.POINTER(ctypes.c_char_p),
        ctypes.POINTER(ctypes.c_char_p),
    ]
    lib.asn1_list_supported_types.restype = ctypes.c_int

    lib.asn1_free_buffer.argtypes = [ctypes.c_void_p]
    lib.asn1_free_buffer.restype = None

    _LIB = lib


def _require_lib() -> ctypes.CDLL:
    if _LIB is None:
        load_library()
    assert _LIB is not None
    return _LIB


def _read_and_free_c_string(lib: ctypes.CDLL, ptr: ctypes.c_char_p) -> str:
    if not ptr:
        return "unknown error"
    raw = ctypes.string_at(ptr)
    lib.asn1_free_buffer(ctypes.cast(ptr, ctypes.c_void_p))
    return raw.decode("utf-8", errors="replace")


def list_supported_types() -> List[str]:
    lib = _require_lib()
    out_json = ctypes.c_char_p()
    err_ptr = ctypes.c_char_p()

    rc = lib.asn1_list_supported_types(ctypes.byref(out_json), ctypes.byref(err_ptr))
    if rc != 0:
        raise ASN1BridgeError(_read_and_free_c_string(lib, err_ptr))

    try:
        return json.loads(ctypes.string_at(out_json).decode("utf-8"))
    finally:
        lib.asn1_free_buffer(ctypes.cast(out_json, ctypes.c_void_p))


def format_supported_types() -> str:
    supported_types = sorted(list_supported_types())
    lines = ["Supported types:"]
    lines.extend(f"  - {type_name}" for type_name in supported_types)
    return "\n".join(lines)


def print_supported_types() -> None:
    print(format_supported_types())


def encode_der(type_name: str, data: Union[str, dict]) -> bytes:
    lib = _require_lib()
    if isinstance(data, dict):
        json_text = json.dumps(data, ensure_ascii=False)
    else:
        json_text = data

    out_ptr = ctypes.c_void_p()
    out_len = ctypes.c_size_t()
    err_ptr = ctypes.c_char_p()

    rc = lib.asn1_json_to_der(
        type_name.encode("utf-8"),
        json_text.encode("utf-8"),
        ctypes.byref(out_ptr),
        ctypes.byref(out_len),
        ctypes.byref(err_ptr),
    )
    if rc != 0:
        raise ASN1BridgeError(_read_and_free_c_string(lib, err_ptr))

    try:
        return ctypes.string_at(out_ptr, out_len.value)
    finally:
        lib.asn1_free_buffer(out_ptr)


def decode_der(type_name: str, der: bytes, as_dict: bool = True) -> Union[str, Any]:
    lib = _require_lib()
    in_buf = ctypes.create_string_buffer(der)
    out_json = ctypes.c_char_p()
    err_ptr = ctypes.c_char_p()

    rc = lib.asn1_der_to_json(
        type_name.encode("utf-8"),
        ctypes.cast(in_buf, ctypes.c_void_p),
        len(der),
        ctypes.byref(out_json),
        ctypes.byref(err_ptr),
    )
    if rc != 0:
        raise ASN1BridgeError(_read_and_free_c_string(lib, err_ptr))

    try:
        json_text = ctypes.string_at(out_json).decode("utf-8")
    finally:
        lib.asn1_free_buffer(ctypes.cast(out_json, ctypes.c_void_p))

    return json.loads(json_text) if as_dict else json_text


def json_to_der(data: Union[str, dict]) -> bytes:
    return encode_der(DEFAULT_TYPE, data)


def der_to_json(der: bytes, as_dict: bool = True) -> Union[str, Any]:
    return decode_der(DEFAULT_TYPE, der, as_dict=as_dict)
