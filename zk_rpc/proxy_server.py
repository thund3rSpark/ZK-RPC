from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import asyncio
from typing import Dict, List, Optional, Any
import json
import hashlib

from .models import RPCRequest, WebSocketMessage, RequestMetrics
from .zk_prover import PythonZKProver
from .encrypted_cache import AsyncEncryptedCache
from .mixnet_client import MixnetClient, CoverTrafficGenerator

class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
    
    async def broadcast(self, message: WebSocketMessage):
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message.json())
            except Exception as e:
                print(f"WebSocket broadcast error: {e}")
                disconnected.append(connection)
        
        # Remove disconnected clients
        for connection in disconnected:
            self.disconnect(connection)

class ZKRPCProxy:
    def __init__(self, rpc_url: str = "https://eth-mainnet.g.alchemy.com/v2/demo"):
        self.app = FastAPI(title="ZK-RPC Hybrid Proxy")
        self.manager = ConnectionManager()
        self.rpc_url = rpc_url
        
        # Initialize components
        self.zk_prover = PythonZKProver()
        self.cache = AsyncEncryptedCache()
        self.mixnet_client = MixnetClient()
        self.cover_traffic = CoverTrafficGenerator(self.mixnet_client, rpc_url)
        
        # State tracking
        self.request_count = 0
        self.sessions: Dict[str, Dict] = {}
        self.request_metrics: Dict[int, RequestMetrics] = {}
        
        self._setup_routes()
        self._setup_middleware()
    
    def _setup_middleware(self):
        """Setup CORS and other middleware."""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    
    def _setup_routes(self):
        """Setup FastAPI routes."""
        
        @self.app.get("/")
        async def root():
            return {"message": "ZK-RPC Hybrid Proxy", "status": "running"}
        
        @self.app.post("/rpc")
        async def handle_rpc(request: RPCRequest):
            return await self._handle_rpc_request(request)
        
        @self.app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            await self.manager.connect(websocket)
            try:
                while True:
                    # Keep connection alive
                    await websocket.receive_text()
            except WebSocketDisconnect:
                self.manager.disconnect(websocket)
        
        @self.app.get("/stats")
        async def get_stats():
            return await self._get_system_stats()
        
        @self.app.post("/session/start")
        async def start_session():
            session_id = hashlib.sha256(str(asyncio.get_event_loop().time()).encode()).hexdigest()
            self.sessions[session_id] = {
                "created_at": asyncio.get_event_loop().time(),
                "request_count": 0
            }
            return {"session_id": session_id}
        
        @self.app.post("/cover/start")
        async def start_cover_traffic():
            await self.cover_traffic.start()
            return {"status": "cover_traffic_started"}
        
        @self.app.post("/cover/stop")
        async def stop_cover_traffic():
            await self.cover_traffic.stop()
            return {"status": "cover_traffic_stopped"}
    
    async def _handle_rpc_request(self, request: RPCRequest) -> Dict[str, Any]:
        """Handle incoming RPC request with privacy stack."""
        
        self.request_count += 1
        request_id = self.request_count
        
        metrics = RequestMetrics(
            request_id=request_id,
            method=request.method,
            start_time=self._current_timestamp(),
            stages=[]
        )
        
        self.request_metrics[request_id] = metrics
        
        # Broadcast start event
        await self._broadcast_event("request_start", {
            "id": request_id,
            "method": request.method,
            "timestamp": metrics.start_time,
            "stage": "initial"
        })
        
        try:
            # 1. Check encrypted cache
            address = request.params[0] if request.params else None
            user_secret = "demo-secret"
            
            cached_result = None
            if address and request.method in ["eth_getBalance", "eth_call"]:
                cached_result = self.cache.get(address, request.method, request.params, user_secret)
                if cached_result:
                    await self._broadcast_event("cache_hit", {
                        "id": request_id,
                        "method": request.method,
                        "timestamp": self._current_timestamp()
                    })
                    metrics.used_cache = True
                    return cached_result
                else:
                    await self._broadcast_event("cache_miss", {
                        "id": request_id,
                        "method": request.method,
                        "timestamp": self._current_timestamp()
                    })
            
            # 2. Generate ZK proof for private query
            zk_proof = None
            if address and request.method == "eth_getBalance":
                await self._broadcast_event("zk_generation_start", {
                    "id": request_id,
                    "timestamp": self._current_timestamp()
                })
                
                try:
                    private_key = "0x1234567890abcdef"
                    expected_balance = 0
                    
                    zk_proof_data = await self.zk_prover.generate_balance_proof(
                        private_key, address, expected_balance, json.dumps(request.dict())
                    )
                    zk_proof = zk_proof_data.dict()
                    
                    await self._broadcast_event("zk_generation_complete", {
                        "id": request_id,
                        "timestamp": self._current_timestamp(),
                        "proof_id": zk_proof_data.encrypted_query[:8] + "..."
                    })
                    metrics.used_zk_proof = True
                except Exception as e:
                    print(f"ZK proof generation failed: {e}")
                    await self._broadcast_event("zk_generation_failed", {
                        "id": request_id,
                        "error": str(e),
                        "timestamp": self._current_timestamp()
                    })
            
            # 3. Route through mixnet
            await self._broadcast_event("mixnet_start", {
                "id": request_id,
                "timestamp": self._current_timestamp()
            })
            
            result = await self._route_through_mixnet(request, zk_proof, metrics)
            
            # 4. Cache the result
            if address and request.method in ["eth_getBalance", "eth_call"]:
                self.cache.set(address, request.method, request.params, result, user_secret)
            
            # Update metrics
            metrics.end_time = self._current_timestamp()
            metrics.latency = metrics.end_time - metrics.start_time
            
            await self._broadcast_event("request_complete", {
                "id": request_id,
                "method": request.method,
                "latency": metrics.latency,
                "proof_used": metrics.used_zk_proof,
                "cache_saved": True,
                "timestamp": metrics.end_time
            })
            
            return result
            
        except Exception as e:
            await self._broadcast_event("request_error", {
                "id": request_id,
                "error": str(e),
                "timestamp": self._current_timestamp()
            })
            raise HTTPException(status_code=500, detail=str(e))
    
    async def _route_through_mixnet(self, request: RPCRequest, zk_proof: Optional[Dict],
                                   metrics: RequestMetrics) -> Dict:
        """Route request through mixnet."""
        
        try:
            async with self.mixnet_client:
                result = await self.mixnet_client.send_through_mixnet(
                    self.rpc_url,
                    request.dict(),
                    zk_proof
                )
            
            await self._broadcast_event("mixnet_complete", {
                "id": metrics.request_id,
                "timestamp": self._current_timestamp()
            })
            
            return result
            
        except Exception as e:
            await self._broadcast_event("mixnet_failed", {
                "id": metrics.request_id,
                "error": str(e),
                "timestamp": self._current_timestamp()
            })
            raise
    
    async def _get_system_stats(self) -> Dict[str, Any]:
        """Get system statistics."""
        return {
            "requests_processed": self.request_count,
            "active_sessions": len(self.sessions),
            "cache_stats": self.cache.get_stats(),
            "active_connections": len(self.manager.active_connections),
            "cover_traffic_running": self.cover_traffic.is_running
        }
    
    async def _broadcast_event(self, event_type: str, data: Dict[str, Any]):
        """Broadcast event to all WebSocket clients."""
        message = WebSocketMessage(
            type=event_type,
            data=data,
            timestamp=self._current_timestamp()
        )
        await self.manager.broadcast(message)
    
    def _current_timestamp(self) -> int:
        """Get current timestamp in milliseconds."""
        import time
        return int(time.time() * 1000)
    
    async def startup(self):
        """Startup tasks."""
        await self.cache.start_cleanup_task()
        print("ZK-RPC Hybrid Proxy started")
    
    async def shutdown(self):
        """Shutdown tasks."""
        await self.cover_traffic.stop()
        await self.cache.stop_cleanup_task()
        print("ZK-RPC Hybrid Proxy stopped")

async def create_app():
    """Factory function to create the FastAPI app."""
    proxy = ZKRPCProxy()
    
    @proxy.app.on_event("startup")
    async def startup():
        await proxy.startup()
    
    @proxy.app.on_event("shutdown") 
    async def shutdown():
        await proxy.shutdown()
    
    return proxy.app