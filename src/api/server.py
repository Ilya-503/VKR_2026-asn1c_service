from __future__ import annotations

import base64
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.bridge_py.asn1_bridge import ASN1BridgeError, decode_der, encode_der, list_supported_types, load_library


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_library()
    yield


class EncodeRequest(BaseModel):
    type_name: str = Field(..., description="ASN.1 type name, e.g. CAM-PDU-Descriptions.CAM")
    payload: Dict[str, Any] = Field(..., description="JSON payload for JER decode")


class EncodeResponse(BaseModel):
    type_name: str
    der_base64: str
    der_hex: str
    der_len: int


class DecodeRequest(BaseModel):
    type_name: str = Field(..., description="ASN.1 type name, e.g. CAM-PDU-Descriptions.CAM")
    der_base64: str = Field(..., description="Base64-encoded DER bytes")


class DecodeResponse(BaseModel):
    type_name: str
    payload: Dict[str, Any]


class TypesResponse(BaseModel):
    supported_types: List[str]


#class HealthResponse(BaseModel):
#    status: str
#    supported_types_count: int


app = FastAPI(
    title="ASN.1 Bridge API",
    version="1.0.0",
    description="REST API for JSON<->DER conversion via asn1c bridge",
    lifespan=lifespan,
)


def _bridge_error(exc: Exception) -> HTTPException:
    return HTTPException(status_code=400, detail=str(exc))


@app.get("/v1/types", response_model=TypesResponse)
def get_types() -> TypesResponse:
    try:
        types = sorted(list_supported_types())
    except ASN1BridgeError as exc:
        raise _bridge_error(exc)
    return TypesResponse(supported_types=types)


@app.post("/v1/encode", response_model=EncodeResponse)
def encode(req: EncodeRequest) -> EncodeResponse:
    try:
        der = encode_der(req.type_name, req.payload)
    except ASN1BridgeError as exc:
        raise _bridge_error(exc)
    return EncodeResponse(
        type_name=req.type_name,
        der_base64=base64.b64encode(der).decode("ascii"),
        der_hex=der.hex(),
        der_len=len(der),
    )


@app.post("/v1/decode", response_model=DecodeResponse)
def decode(req: DecodeRequest) -> DecodeResponse:
    try:
        der = base64.b64decode(req.der_base64, validate=True)
    except Exception:
        raise HTTPException(status_code=400, detail="invalid base64 in der_base64")

    try:
        payload = decode_der(req.type_name, der, as_dict=True)
    except ASN1BridgeError as exc:
        raise _bridge_error(exc)

    return DecodeResponse(type_name=req.type_name, payload=payload)
