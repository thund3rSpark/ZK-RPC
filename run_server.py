#!/usr/bin/env python3
"""
ZK-RPC Hybrid Server Runner
"""

import asyncio
import uvicorn
from zk_rpc.proxy_server import create_app
import argparse
import sys

async def main():
    """Main server entry point"""
    parser = argparse.ArgumentParser(description="ZK-RPC Hybrid Server")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--rpc-url", default="https://eth-mainnet.g.alchemy.com/v2/demo", 
                       help="Ethereum RPC URL")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    
    args = parser.parse_args()
    
    print("🔐 Starting ZK-RPC Hybrid Server...")
    print(f"📍 Host: {args.host}:{args.port}")
    print(f"📡 RPC Endpoint: {args.rpc_url}")
    print("🌐 WebSocket: ws://localhost:8000/ws")
    print("=" * 50)
    
    app = await create_app()
    
    config = uvicorn.Config(
        app,
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level="info"
    )
    
    server = uvicorn.Server(config)
    await server.serve()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"❌ Server error: {e}")
        sys.exit(1)