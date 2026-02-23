import asyncio
from typing import Dict, Any, Optional
import json
import httpx

class MixnetClient:
    def __init__(self, socks_proxy: str = "socks5://127.0.0.1:1080"):
        self.socks_proxy = socks_proxy
        self.client: Optional[httpx.AsyncClient] = None
        
    async def __aenter__(self):
        await self.connect()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def connect(self):
        """Create async HTTP client."""
        # For demo, we'll use direct connection.
        # In production, configure SOCKS/SOCKS5 proxy via httpx proxies.
        if self.client is None:
            self.client = httpx.AsyncClient()
    
    async def close(self):
        """Close the session."""
        if self.client:
            await self.client.aclose()
            self.client = None
    
    async def send_request(
        self, 
        url: str, 
        data: Dict[str, Any],
        headers: Optional[Dict[str, str]] = None,
        timeout: int = 30
    ) -> Dict[str, Any]:
        """Send request through mixnet (simulated)."""
        
        if not self.client:
            await self.connect()
        
        default_headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'ZK-RPC-Hybrid/1.0'
        }
        
        if headers:
            default_headers.update(headers)
        
        try:
            # Simulate mixnet by adding delay
            await asyncio.sleep(0.3)
            
            response = await self.client.post(
                url,
                json=data,
                headers=default_headers,
                timeout=timeout,
            )
            response.raise_for_status()
            return response.json()
                
        except Exception as e:
            raise Exception(f"Mixnet request failed: {str(e)}")
    
    async def send_through_mixnet(
        self,
        rpc_url: str,
        request_data: Dict[str, Any],
        zk_proof: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Send RPC request through mixnet with optional ZK proof."""
        
        headers = {}
        if zk_proof:
            headers['X-ZK-Proof'] = 'true'
            request_data['zkProof'] = zk_proof
        
        return await self.send_request(rpc_url, request_data, headers)

class CoverTrafficGenerator:
    def __init__(self, mixnet_client: MixnetClient, rpc_url: str):
        self.mixnet_client = mixnet_client
        self.rpc_url = rpc_url
        self.is_running = False
        self.task: Optional[asyncio.Task] = None
        
        # Pre-generated addresses for cover traffic
        self.cover_addresses = [
            '0x742Ef6b6c7b15E4d83A8cE8B8b9e5E9F2a8C1d2e',
            '0x8f34E2d4c6F5a1B9c7D8e4f2a3B6C5D8E9F0A1B2',
            '0x3A4b5C6d7E8f9A0b1C2d3E4f5A6b7C8d9E0f1A2',
            '0xB3c4D5e6F7A8b9C0d1E2f3A4b5C6d7E8f9A0b1C2'
        ]
    
    async def start(self, interval: float = 5.0):
        """Start generating cover traffic."""
        if self.is_running:
            return
            
        self.is_running = True
        self.task = asyncio.create_task(self._cover_traffic_loop(interval))
        print(f"Cover traffic generator started with {interval}s interval")
    
    async def stop(self):
        """Stop cover traffic generation."""
        self.is_running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
            self.task = None
        print("Cover traffic generator stopped")
    
    async def _cover_traffic_loop(self, interval: float):
        """Generate cover traffic at regular intervals."""
        request_id = 0
        
        while self.is_running:
            try:
                request_id += 1
                address = self.cover_addresses[request_id % len(self.cover_addresses)]
                
                cover_request = {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "method": "eth_getBalance",
                    "params": [address, "latest"]
                }
                
                print(f"[COVER #{request_id}] Sending fake balance check...")
                
                # Send through mixnet
                await self.mixnet_client.send_through_mixnet(
                    self.rpc_url, 
                    cover_request
                )
                
                print(f"[COVER #{request_id}] Cover request completed")
                
                await asyncio.sleep(interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"[COVER] Error: {e}")
                await asyncio.sleep(interval)