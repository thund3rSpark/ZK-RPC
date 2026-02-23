#!/usr/bin/env python3
"""
Nym Mixnet Setup Script for ZK-RPC
"""

import subprocess
import os
import sys
import urllib.request
import platform

class NymSetup:
    def __init__(self):
        self.system = platform.system().lower()
        self.arch = platform.machine().lower()
        
    def download_nym(self):
        """Download Nym SOCKS5 client"""
        # This is a simplified version - in production, you'd download the actual binary
        # based on the detected platform and architecture
        
        nym_urls = {
            "linux": "https://github.com/nymtech/nym/releases/download/v1.1.2/nym-socks5-client",
            "darwin": "https://github.com/nymtech/nym/releases/download/v1.1.2/nym-socks5-client", 
            "windows": "https://github.com/nymtech/nym/releases/download/v1.1.2/nym-socks5-client.exe"
        }
        
        url = nym_urls.get(self.system)
        if not url:
            print(f"❌ Unsupported platform: {self.system}")
            return False
        
        filename = "nym-socks5-client.exe" if self.system == "windows" else "nym-socks5-client"
        
        if os.path.exists(filename):
            print(f"✅ Nym client already exists: {filename}")
            return True
        
        print(f"📥 Downloading Nym client for {self.system}...")
        try:
            urllib.request.urlretrieve(url, filename)
            
            if self.system != "windows":
                os.chmod(filename, 0o755)
                
            print(f"✅ Downloaded: {filename}")
            return True
            
        except Exception as e:
            print(f"❌ Download failed: {e}")
            return False
    
    def init_nym(self):
        """Initialize Nym client"""
        cmd = ["./nym-socks5-client", "init", "--id", "zk-rpc-python", 
               "--provider", "8xwT7eMPKZVjKqK17eMKb2NxKN1GjURVDVQcGLS6WuJz"]
        
        try:
            print("🔧 Initializing Nym client...")
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ Nym client initialized successfully")
                return True
            else:
                print(f"❌ Nym init failed: {result.stderr}")
                return False
                
        except Exception as e:
            print(f"❌ Nym init error: {e}")
            return False
    
    def run_nym(self):
        """Run Nym client in background"""
        cmd = ["./nym-socks5-client", "run", "--id", "zk-rpc-python"]
        
        try:
            print("🚀 Starting Nym SOCKS5 client...")
            print("📍 SOCKS5 proxy will be available at: 127.0.0.1:1080")
            print("💡 Keep this terminal open and start the ZK-RPC server in another terminal")
            print("=" * 60)
            
            subprocess.run(cmd)
            return True
            
        except KeyboardInterrupt:
            print("\n👋 Nym client stopped by user")
            return True
        except Exception as e:
            print(f"❌ Failed to start Nym: {e}")
            return False
    
    def setup(self):
        """Complete setup process"""
        print("🔐 ZK-RPC Hybrid - Nym Mixnet Setup")
        print("=" * 50)
        
        if not self.download_nym():
            return False
        
        if not self.init_nym():
            return False
        
        return self.run_nym()

def main():
    """Main setup entry point"""
    setup = NymSetup()
    
    if len(sys.argv) > 1 and sys.argv[1] == "setup":
        # Just setup, don't run
        setup.download_nym()
        setup.init_nym()
        print("✅ Setup complete. Run './nym-socks5-client run --id zk-rpc-python' to start Nym")
    else:
        # Setup and run
        setup.setup()

if __name__ == "__main__":
    main()