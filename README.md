# ZK-RPC Hybrid Proxy

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)

A privacy-preserving RPC proxy that sits between a user and a blockchain provider (e.g., Alchemy, Infura). It obfuscates metadata, IP addresses, and query details using a hybrid privacy stack including Zero-Knowledge proofs and Mixnet routing.

---

## 🔐 Core Privacy Features

- **Zero-Knowledge Proofs**: Generates proofs for sensitive queries (like `eth_getBalance`) to verify state without exposing full query parameters to the provider.
- **Mixnet Routing (Nym)**: Routes all outgoing RPC requests through the Nym mixnet, effectively hiding your IP address and breaking linkability between requests.
- **Cover Traffic Generation**: Automatically generates "noise" traffic to mask real user activity, making it impossible to distinguish between actual queries and background noise.
- **Encrypted Async Caching**: Caches common results locally using encryption, reducing the number of external calls and protecting against timing attacks.
- **Real-Time Visualizer**: A built-in WebSocket-based visualizer to monitor the privacy lifecycle of every request.

## 🏗 How It Works

```mermaid
graph LR
    A[Client App] --> B[ZK-RPC Proxy]
    subgraph Privacy Stack
    B --> C{Cache Hit?}
    C -- No --> D[ZK Prover]
    D --> E[Mixnet Client]
    E --> F[Cover Traffic]
    end
    F --> G[Ethereum RPC Node]
```

1. **Request Interception**: The proxy receives a standard JSON-RPC request.
2. **ZK Proof Generation**: For supported methods, a cryptographic proof is generated.
3. **Anonymization**: The request is packetized and sent through multiple Nym mixnodes.
4. **Obfuscation**: Background "cover traffic" flows continuously to make real traffic indistinguishable.
5. **Caching**: Results are stored in an encrypted cache for future performance and privacy.

---

## 🚀 Getting Started

### Prerequisites

- Python 3.9+
- A running Nym client (optional for demo, recommended for production)
- An Ethereum RPC URL (e.g., Alchemy/Infura)

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/thund3rSpark/ZK-RPC.git
   cd ZK-RPC
   ```

2. **Set up virtual environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

### Configuration

You can configure the proxy via command-line arguments:

| Argument | Default | Description |
|----------|---------|-------------|
| `--host` | `127.0.0.1` | Host to bind the server to |
| `--port` | `8000` | Port for the proxy server |
| `--rpc-url` | Alchemy Demo | Your Ethereum RPC provider URL |

---

## 🛠 Usage

1. **Start the Proxy Server**:
   ```bash
   python run_server.py --rpc-url YOUR_ALCHEMY_URL
   ```

2. **Monitor Traffic (Visualizer)**:
   Point your browser or frontend to `ws://localhost:8000/ws` to see real-time privacy events.

3. **Send RPC Requests**:
   Point your wallet or script to the proxy:
   ```bash
   curl -X POST http://localhost:8000/rpc \
     -H "Content-Type: application/json" \
     -d '{"jsonrpc":"2.0","method":"eth_getBalance","params":["0x...","latest"],"id":1}'
   ```

## 📂 Project Structure

- `zk_rpc/`: Core package containing proxy logic, ZK prover, and mixnet client.
- `contracts/`: Solidity demo contracts for privacy state verification.
- `frontend/`: Streamlit-based visualizer for the privacy workflow.
- `run_server.py`: Entry point for starting the hybrid proxy.

---

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.
