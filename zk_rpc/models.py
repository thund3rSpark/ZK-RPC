from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from enum import Enum

class RPCRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: int
    method: str
    params: List[Any] = []

class ZKProofData(BaseModel):
    proof: Dict[str, Any]
    public_signals: List[str]
    encrypted_query: str
    timestamp: int

class CacheEntry(BaseModel):
    iv: str
    data: str
    auth_tag: str
    timestamp: int

class RequestMetrics(BaseModel):
    request_id: int
    method: str
    start_time: int
    end_time: Optional[int] = None
    latency: Optional[int] = None
    used_cache: bool = False
    used_zk_proof: bool = False
    stages: List[str] = []

class WebSocketMessage(BaseModel):
    type: str
    data: Dict[str, Any]
    timestamp: int