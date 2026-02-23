import asyncio
import websockets
import json
import tkinter as tk
from tkinter import ttk, scrolledtext
import threading
from dataclasses import dataclass
from typing import Dict, Any
import time

@dataclass
class PrivacyMetrics:
    total_requests: int = 0
    cache_hits: int = 0
    zk_proofs: int = 0
    mixnet_requests: int = 0
    cover_traffic: int = 0

class ZKVisualizer:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ZK-RPC Hybrid Visualizer")
        self.root.geometry("1200x800")
        
        self.metrics = PrivacyMetrics()
        self.connected = False
        
        self.setup_ui()
        self.websocket_thread = None
        
    def setup_ui(self):
        """Setup the Tkinter UI"""
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Header
        header = ttk.Label(main_frame, text="🔐 ZK-RPC + Mixnet Hybrid", 
                          font=("Arial", 16, "bold"))
        header.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Metrics frame
        metrics_frame = ttk.LabelFrame(main_frame, text="Privacy Metrics", padding="10")
        metrics_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Metrics labels
        self.metric_vars = {}
        metrics = [
            ("Total Requests", "total_requests"),
            ("Cache Hit Rate", "cache_hit_rate"), 
            ("ZK Proofs Generated", "zk_proofs"),
            ("Mixnet Requests", "mixnet_requests"),
            ("Cover Traffic", "cover_traffic"),
            ("Privacy Score", "privacy_score")
        ]
        
        for i, (label, key) in enumerate(metrics):
            ttk.Label(metrics_frame, text=label + ":").grid(row=i//3, column=(i%3)*2, sticky=tk.W)
            var = tk.StringVar(value="0")
            ttk.Label(metrics_frame, textvariable=var, font=("Arial", 10, "bold")).grid(
                row=i//3, column=(i%3)*2+1, sticky=tk.W)
            self.metric_vars[key] = var
        
        # Privacy layers frame
        layers_frame = ttk.LabelFrame(main_frame, text="Privacy Stack", padding="10")
        layers_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.layer_vars = {}
        layers = [
            ("💾 Encrypted Cache", "cache"),
            ("🔏 ZK Proofs", "zk"),
            ("🌫️ Mixnet Routing", "mixnet"), 
            ("🎭 Cover Traffic", "cover")
        ]
        
        for i, (label, key) in enumerate(layers):
            var = tk.StringVar(value="● Active")
            ttk.Label(layers_frame, text=label, font=("Arial", 10)).grid(
                row=i, column=0, sticky=tk.W)
            ttk.Label(layers_frame, textvariable=var, foreground="green").grid(
                row=i, column=1, sticky=tk.W)
            self.layer_vars[key] = var
        
        # Request flow visualization
        flow_frame = ttk.LabelFrame(main_frame, text="Request Flow", padding="10")
        flow_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))

        self.flow_labels = {}
        flow_steps = [
            ("👛 Wallet", "wallet"),
            ("💾 Cache", "cache"),
            ("🔏 ZK Proof", "zk"),
            ("🌫️ Mixnet", "mixnet"),
            ("🔗 RPC", "rpc"),
        ]

        # Place steps and arrows in alternating columns: step, arrow, step, ...
        col = 0
        for idx, (label, key) in enumerate(flow_steps):
            lbl = ttk.Label(
                flow_frame,
                text=label,
                font=("Arial", 10),
                relief="solid",
                padding="5",
                width=12,
            )
            lbl.grid(row=0, column=col, padx=5)
            self.flow_labels[key] = lbl

            # Add arrow after each step except the last
            if idx < len(flow_steps) - 1:
                col += 1
                ttk.Label(flow_frame, text="→", font=("Arial", 12)).grid(
                    row=0, column=col, padx=2
                )

            col += 1
        
        # Activity logs frame
        log_frame = ttk.LabelFrame(main_frame, text="Live Activity Logs", padding="10")
        log_frame.grid(row=4, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Create notebook for different log types
        notebook = ttk.Notebook(log_frame)
        notebook.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Metrics log
        metrics_log_frame = ttk.Frame(notebook)
        self.metrics_log = scrolledtext.ScrolledText(metrics_log_frame, height=8, width=80)
        self.metrics_log.pack(fill=tk.BOTH, expand=True)
        notebook.add(metrics_log_frame, text="📊 Metrics")
        
        # ZK Proof log
        zk_log_frame = ttk.Frame(notebook)
        self.zk_log = scrolledtext.ScrolledText(zk_log_frame, height=8, width=80)
        self.zk_log.pack(fill=tk.BOTH, expand=True)
        notebook.add(zk_log_frame, text="🔐 ZK Proofs")
        
        # Network log
        network_log_frame = ttk.Frame(notebook)
        self.network_log = scrolledtext.ScrolledText(network_log_frame, height=8, width=80)
        self.network_log.pack(fill=tk.BOTH, expand=True)
        notebook.add(network_log_frame, text="🌐 Network")
        
        # Control buttons
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=5, column=0, columnspan=3, pady=10)
        
        ttk.Button(control_frame, text="Start Cover Traffic", 
                  command=self.start_cover_traffic).grid(row=0, column=0, padx=5)
        ttk.Button(control_frame, text="Stop Cover Traffic",
                  command=self.stop_cover_traffic).grid(row=0, column=1, padx=5)
        ttk.Button(control_frame, text="Clear Logs",
                  command=self.clear_logs).grid(row=0, column=2, padx=5)
        
        # Connection status
        self.connection_var = tk.StringVar(value="🔴 Disconnected")
        ttk.Label(control_frame, textvariable=self.connection_var, 
                 foreground="red").grid(row=0, column=3, padx=20)
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)
        
    def start_cover_traffic(self):
        """Start cover traffic generation"""
        asyncio.run_coroutine_threadsafe(self._send_cover_command("start"), self.loop)
        self.log_activity("Cover traffic started", "network")
        
    def stop_cover_traffic(self):
        """Stop cover traffic generation"""
        asyncio.run_coroutine_threadsafe(self._send_cover_command("stop"), self.loop)
        self.log_activity("Cover traffic stopped", "network")
        
    async def _send_cover_command(self, action: str):
        """Send cover traffic command to server"""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.post(f"http://localhost:8000/cover/{action}")
                if response.status_code == 200:
                    print(f"Cover traffic {action}ed successfully")
        except Exception as e:
            print(f"Failed to {action} cover traffic: {e}")
    
    def log_activity(self, message: str, log_type: str = "metrics"):
        """Add message to appropriate log"""
        timestamp = time.strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        def update_log():
            if log_type == "metrics":
                self.metrics_log.insert(tk.END, log_entry)
                self.metrics_log.see(tk.END)
            elif log_type == "zk":
                self.zk_log.insert(tk.END, log_entry)
                self.zk_log.see(tk.END)
            elif log_type == "network":
                self.network_log.insert(tk.END, log_entry)
                self.network_log.see(tk.END)
        
        self.root.after(0, update_log)
    
    def clear_logs(self):
        """Clear all log windows"""
        self.metrics_log.delete(1.0, tk.END)
        self.zk_log.delete(1.0, tk.END)
        self.network_log.delete(1.0, tk.END)
    
    def update_metric(self, key: str, value: Any):
        """Update a metric display"""
        def update():
            self.metric_vars[key].set(str(value))
        self.root.after(0, update)
    
    def highlight_flow_step(self, step: str, active: bool = True):
        """Highlight a step in the request flow"""
        def update():
            label = self.flow_labels[step]
            if active:
                label.configure(background="light green", relief="raised")
            else:
                label.configure(background="SystemButtonFace", relief="solid")
        self.root.after(0, update)
    
    def update_layer_status(self, layer: str, status: str, color: str = "green"):
        """Update privacy layer status"""
        def update():
            self.layer_vars[layer].set(status)
            # Color could be implemented with custom styling
        self.root.after(0, update)
    
    async def connect_websocket(self):
        """Connect to WebSocket server for real-time updates"""
        uri = "ws://localhost:8000/ws"
        
        while True:
            try:
                async with websockets.connect(uri) as websocket:
                    self.connected = True
                    self.root.after(0, lambda: self.connection_var.set("🟢 Connected"))
                    self.log_activity("Connected to ZK-RPC server", "metrics")
                    
                    while True:
                        message = await websocket.recv()
                        await self.handle_websocket_message(message)
                        
            except Exception as e:
                self.connected = False
                self.root.after(0, lambda: self.connection_var.set("🔴 Disconnected"))
                self.log_activity(f"WebSocket error: {e}, reconnecting...", "metrics")
                await asyncio.sleep(5)  # Wait before reconnecting
    
    async def handle_websocket_message(self, message: str):
        """Handle incoming WebSocket messages"""
        try:
            data = json.loads(message)
            msg_type = data.get("type")
            msg_data = data.get("data", {})
            
            if msg_type == "request_start":
                await self.handle_request_start(msg_data)
            elif msg_type == "cache_hit":
                await self.handle_cache_hit(msg_data)
            elif msg_type == "cache_miss":
                await self.handle_cache_miss(msg_data)
            elif msg_type == "zk_generation_start":
                await self.handle_zk_start(msg_data)
            elif msg_type == "zk_generation_complete":
                await self.handle_zk_complete(msg_data)
            elif msg_type == "mixnet_start":
                await self.handle_mixnet_start(msg_data)
            elif msg_type == "mixnet_complete":
                await self.handle_mixnet_complete(msg_data)
            elif msg_type == "request_complete":
                await self.handle_request_complete(msg_data)
                
        except Exception as e:
            print(f"Error handling WebSocket message: {e}")
    
    async def handle_request_start(self, data: Dict[str, Any]):
        """Handle request start event"""
        request_id = data["id"]
        method = data["method"]
        
        self.metrics.total_requests += 1
        self.update_metric("total_requests", self.metrics.total_requests)
        
        self.log_activity(f"→ Request #{request_id}: {method}", "metrics")
        self.highlight_flow_step("wallet", True)
        
        # Calculate privacy score
        privacy_score = self.calculate_privacy_score()
        self.update_metric("privacy_score", f"{privacy_score}%")
    
    async def handle_cache_hit(self, data: Dict[str, Any]):
        """Handle cache hit event"""
        request_id = data["id"]
        self.metrics.cache_hits += 1
        
        hit_rate = (self.metrics.cache_hits / self.metrics.total_requests * 100) 
        self.update_metric("cache_hit_rate", f"{hit_rate:.1f}%")
        
        self.log_activity(f"✓ Cache hit for request #{request_id}", "metrics")
        self.highlight_flow_step("cache", True)
        
        # Reset cache highlight after delay
        asyncio.create_task(self.reset_highlight("cache"))
    
    async def handle_cache_miss(self, data: Dict[str, Any]):
        """Handle cache miss event"""
        request_id = data["id"]
        self.log_activity(f"✗ Cache miss for request #{request_id}", "metrics")
        self.highlight_flow_step("cache", True)
        await asyncio.sleep(0.5)
        self.highlight_flow_step("cache", False)
    
    async def handle_zk_start(self, data: Dict[str, Any]):
        """Handle ZK proof generation start"""
        request_id = data["id"]
        self.log_activity(f"🔏 Generating ZK proof for request #{request_id}", "zk")
        self.highlight_flow_step("zk", True)
    
    async def handle_zk_complete(self, data: Dict[str, Any]):
        """Handle ZK proof generation complete"""
        request_id = data["id"]
        proof_id = data.get("proof_id", "unknown")
        
        self.metrics.zk_proofs += 1
        self.update_metric("zk_proofs", self.metrics.zk_proofs)
        
        self.log_activity(f"✓ ZK proof generated for request #{request_id}: {proof_id[:8]}...", "zk")
        
        await asyncio.sleep(0.5)
        self.highlight_flow_step("zk", False)
    
    async def handle_mixnet_start(self, data: Dict[str, Any]):
        """Handle mixnet routing start"""
        request_id = data["id"]
        self.log_activity(f"🌫️ Routing request #{request_id} through mixnet", "network")
        self.highlight_flow_step("mixnet", True)
    
    async def handle_mixnet_complete(self, data: Dict[str, Any]):
        """Handle mixnet routing complete"""
        request_id = data["id"]
        self.metrics.mixnet_requests += 1
        self.update_metric("mixnet_requests", self.metrics.mixnet_requests)
        
        self.log_activity(f"✓ Mixnet routing completed for request #{request_id}", "network")
        
        await asyncio.sleep(0.5)
        self.highlight_flow_step("mixnet", False)
        self.highlight_flow_step("rpc", True)
    
    async def handle_request_complete(self, data: Dict[str, Any]):
        """Handle request completion"""
        request_id = data["id"]
        latency = data.get("latency", 0)
        proof_used = data.get("proof_used", False)
        
        self.log_activity(
            f"✅ Request #{request_id} completed in {latency}ms " +
            f"(ZK: {'✓' if proof_used else '✗'})", 
            "metrics"
        )
        
        # Reset all highlights
        for step in self.flow_labels:
            self.highlight_flow_step(step, False)
    
    async def reset_highlight(self, step: str, delay: float = 1.0):
        """Reset step highlight after delay"""
        await asyncio.sleep(delay)
        self.highlight_flow_step(step, False)
    
    def calculate_privacy_score(self) -> int:
        """Calculate overall privacy score based on metrics"""
        base_score = 80
        
        # Bonus for cache hits (reduces external calls)
        cache_bonus = min(15, (self.metrics.cache_hits / max(1, self.metrics.total_requests)) * 15)
        
        # Bonus for ZK proofs
        zk_bonus = min(5, self.metrics.zk_proofs * 0.5)
        
        return min(98, int(base_score + cache_bonus + zk_bonus))
    
    def start_websocket_thread(self):
        """Start WebSocket connection in a separate thread"""
        def run_websocket():
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            self.loop.run_until_complete(self.connect_websocket())
        
        self.websocket_thread = threading.Thread(target=run_websocket, daemon=True)
        self.websocket_thread.start()
    
    def run(self):
        """Start the visualizer"""
        self.start_websocket_thread()
        self.root.mainloop()

# Command line interface for quick testing
class ZKRPCCLI:
    def __init__(self):
        self.visualizer = None
    
    async def test_connection(self):
        """Test connection to ZK-RPC server"""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get("http://localhost:8000/stats")
                if response.status_code == 200:
                    stats = response.json()
                    print("✅ Server is running!")
                    print(f"Requests processed: {stats.get('requests_processed', 0)}")
                    print(f"Cache hit rate: {stats.get('cache_stats', {}).get('hit_rate', '0%')}")
                    return True
        except Exception as e:
            print(f"❌ Cannot connect to server: {e}")
            return False
    
    async def send_test_request(self):
        """Send a test RPC request"""
        test_request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "eth_getBalance",
            "params": ["0x742Ef6b6c7b15E4d83A8cE8B8b9e5E9F2a8C1d2e", "latest"]
        }
        
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.post("http://localhost:8000/rpc", json=test_request)
                result = response.json()
                print("✅ Test request completed!")
                print(f"Result: {result}")
                return True
        except Exception as e:
            print(f"❌ Test request failed: {e}")
            return False
    
    def show_visualizer(self):
        """Launch the visualizer GUI"""
        self.visualizer = ZKVisualizer()
        self.visualizer.run()
    
    async def interactive_mode(self):
        """Run interactive CLI mode"""
        print("🔐 ZK-RPC Hybrid - Interactive Mode")
        print("=" * 40)
        
        while True:
            print("\nOptions:")
            print("1. Test server connection")
            print("2. Send test request") 
            print("3. Launch visualizer")
            print("4. Start cover traffic")
            print("5. Stop cover traffic")
            print("6. Exit")
            
            choice = input("\nEnter choice (1-6): ").strip()
            
            if choice == "1":
                await self.test_connection()
            elif choice == "2":
                await self.send_test_request()
            elif choice == "3":
                print("Launching visualizer...")
                threading.Thread(target=self.show_visualizer, daemon=True).start()
            elif choice == "4":
                await self._send_cover_command("start")
            elif choice == "5":
                await self._send_cover_command("stop")
            elif choice == "6":
                print("Goodbye!")
                break
            else:
                print("Invalid choice")
    
    async def _send_cover_command(self, action: str):
        """Send cover traffic command"""
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.post(f"http://localhost:8000/cover/{action}")
                if response.status_code == 200:
                    print(f"✅ Cover traffic {action}ed")
                else:
                    print(f"❌ Failed to {action} cover traffic")
        except Exception as e:
            print(f"❌ Error: {e}")

async def main():
    """Main entry point"""
    import sys
    
    cli = ZKRPCCLI()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "test":
            await cli.test_connection()
        elif sys.argv[1] == "request":
            await cli.send_test_request()
        elif sys.argv[1] == "visualizer":
            cli.show_visualizer()
        elif sys.argv[1] == "interactive":
            await cli.interactive_mode()
        else:
            print("Usage: python zk_visualizer.py [test|request|visualizer|interactive]")
    else:
        # Default: start visualizer
        cli.show_visualizer()

if __name__ == "__main__":
    # Run the main function in asyncio event loop
    asyncio.run(main())