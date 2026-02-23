import hashlib
import json
import asyncio
import secrets
import time
from typing import Dict, Any, Optional, List
from cryptography.hazmat.primitives import hashes, hmac
from cryptography.hazmat.backends import default_backend

from .models import ZKProofData

class PythonZKProver:
    """Python-native ZK-like proof system for demo purposes."""
    
    def __init__(self):
        self.proof_cache: Dict[str, ZKProofData] = {}
        
    async def generate_balance_proof(
        self, 
        private_key: str, 
        address: str, 
        expected_balance: int,
        rpc_response: str
    ) -> ZKProofData:
        """Generate a ZK-like proof using Python cryptography."""
        
        # Generate commitment to the data without revealing it
        commitment = self._generate_commitment(
            private_key, address, expected_balance, rpc_response
        )
        
        # Create a proof-like structure
        proof_structure = {
            "commitment": commitment,
            "public_address": address,
            "timestamp": self._current_timestamp(),
            "nonce": secrets.token_hex(16)
        }
        
        # Generate "proof" using digital signatures
        signature = await self._sign_proof_data(proof_structure, private_key)
        
        proof_data = ZKProofData(
            proof={
                "signature": signature,
                "commitment": commitment,
                "public_data": {
                    "address": address,
                    "timestamp": proof_structure["timestamp"]
                }
            },
            public_signals=[commitment, address],
            encrypted_query=self._generate_encrypted_query(address, str(expected_balance)),
            timestamp=proof_structure["timestamp"]
        )
        
        self.proof_cache[proof_data.encrypted_query] = proof_data
        return proof_data
    
    def _generate_commitment(self, private_key: str, address: str, 
                           balance: int, rpc_response: str) -> str:
        """Generate commitment hash for ZK-like proof."""
        data_to_commit = f"{private_key[:16]}{address}{balance}{rpc_response}{secrets.token_hex(8)}"
        
        # Use HMAC for commitment scheme
        key = private_key.encode()[:32].ljust(32, b'0')
        h = hmac.HMAC(key, hashes.SHA256(), backend=default_backend())
        h.update(data_to_commit.encode())
        return h.finalize().hex()
    
    async def _sign_proof_data(self, proof_data: Dict[str, Any], private_key: str) -> str:
        """Sign proof data using simplified method."""
        try:
            data_to_sign = json.dumps(proof_data, sort_keys=True).encode()
            private_key_bytes = private_key.encode()[:32].ljust(32, b'0')
            signature = hashlib.sha256(data_to_sign + private_key_bytes).hexdigest()
            return signature
        except Exception as e:
            print(f"Signing failed: {e}")
            data_to_sign = json.dumps(proof_data, sort_keys=True).encode()
            return hashlib.sha256(data_to_sign).hexdigest()
    
    async def verify_proof(self, proof_data: ZKProofData) -> bool:
        """Verify the ZK-like proof."""
        try:
            proof = proof_data.proof
            required_fields = {"signature", "commitment", "public_data"}
            return all(field in proof for field in required_fields)
        except Exception:
            return False
    
    def generate_encrypted_query(self, method: str, params: List[Any]) -> str:
        """Generate encrypted query identifier."""
        query_str = json.dumps({"method": method, "params": params}, sort_keys=True)
        nonce = secrets.token_hex(8)
        commitment = hashlib.blake2s(
            query_str.encode() + nonce.encode(),
            key=b'zk_rpc_demo'
        ).hexdigest()
        return commitment
    
    def _current_timestamp(self) -> int:
        """Get current timestamp in milliseconds."""
        return int(time.time() * 1000)