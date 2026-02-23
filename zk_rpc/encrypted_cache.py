import json
import base64
import hashlib
import time
from typing import Dict, Any, Optional, List
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.backends import default_backend
import os
import asyncio

from .models import CacheEntry

class EncryptedCache:
    def __init__(self):
        self.cache: Dict[str, CacheEntry] = {}
        self.hits = 0
        self.misses = 0
        
    def _derive_key(self, secret: str) -> bytes:
        """Derive encryption key from secret."""
        h = hashes.Hash(hashes.SHA256(), backend=default_backend())
        h.update(secret.encode())
        return h.finalize()
    
    def _generate_iv(self) -> bytes:
        """Generate random initialization vector."""
        return os.urandom(16)
    
    def encrypt_data(self, data: Any, secret_key: str) -> CacheEntry:
        """Encrypt data using AES-GCM."""
        key = self._derive_key(secret_key)
        iv = self._generate_iv()
        
        # Convert data to JSON string
        data_str = json.dumps(data)
        
        # Encrypt using AES-GCM
        encryptor = Cipher(
            algorithms.AES(key),
            modes.GCM(iv),
            backend=default_backend()
        ).encryptor()
        
        encrypted = encryptor.update(data_str.encode()) + encryptor.finalize()
        
        return CacheEntry(
            iv=base64.b64encode(iv).decode(),
            data=base64.b64encode(encrypted).decode(),
            auth_tag=base64.b64encode(encryptor.tag).decode(),
            timestamp=self._current_timestamp()
        )
    
    def decrypt_data(self, encrypted_data: CacheEntry, secret_key: str) -> Optional[Any]:
        """Decrypt data using AES-GCM."""
        try:
            key = self._derive_key(secret_key)
            iv = base64.b64decode(encrypted_data.iv)
            encrypted = base64.b64decode(encrypted_data.data)
            auth_tag = base64.b64decode(encrypted_data.auth_tag)
            
            decryptor = Cipher(
                algorithms.AES(key),
                modes.GCM(iv, auth_tag),
                backend=default_backend()
            ).decryptor()
            
            decrypted = decryptor.update(encrypted) + decryptor.finalize()
            return json.loads(decrypted.decode())
            
        except Exception as e:
            print(f"Decryption failed: {e}")
            return None
    
    def generate_cache_key(self, address: str, method: str, params: List[Any]) -> str:
        """Generate unique cache key."""
        key_data = f"{address}:{method}:{json.dumps(params)}"
        return hashlib.sha256(key_data.encode()).hexdigest()
    
    def set(self, address: str, method: str, params: List[Any], result: Any, secret_key: str) -> str:
        """Store encrypted result in cache."""
        cache_key = self.generate_cache_key(address, method, params)
        encrypted_entry = self.encrypt_data(result, secret_key)
        self.cache[cache_key] = encrypted_entry
        return cache_key
    
    def get(self, address: str, method: str, params: List[Any], secret_key: str) -> Optional[Any]:
        """Retrieve and decrypt cached result."""
        cache_key = self.generate_cache_key(address, method, params)
        encrypted_entry = self.cache.get(cache_key)
        
        if not encrypted_entry:
            self.misses += 1
            return None
        
        # Check if cache entry is expired (5 minutes)
        if self._current_timestamp() - encrypted_entry.timestamp > 300000:
            del self.cache[cache_key]
            self.misses += 1
            return None
        
        decrypted = self.decrypt_data(encrypted_entry, secret_key)
        if decrypted:
            self.hits += 1
        else:
            self.misses += 1
            
        return decrypted
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total = self.hits + self.misses
        hit_rate = (self.hits / total * 100) if total > 0 else 0
        
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": f"{hit_rate:.2f}%",
            "size": len(self.cache),
            "total_requests": total
        }
    
    def _current_timestamp(self) -> int:
        """Get current timestamp in milliseconds."""
        return int(time.time() * 1000)

class AsyncEncryptedCache(EncryptedCache):
    def __init__(self, cleanup_interval: int = 300):
        super().__init__()
        self.cleanup_interval = cleanup_interval
        self._cleanup_task: Optional[asyncio.Task] = None
        
    async def start_cleanup_task(self):
        """Start background cache cleanup task."""
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
    
    async def stop_cleanup_task(self):
        """Stop background cleanup task."""
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
    
    async def _cleanup_loop(self):
        """Background cache cleanup loop."""
        while True:
            await asyncio.sleep(self.cleanup_interval)
            self._cleanup_expired()
    
    def _cleanup_expired(self):
        """Remove expired cache entries."""
        current_time = self._current_timestamp()
        expired_keys = [
            key for key, entry in self.cache.items()
            if current_time - entry.timestamp > 300000  # 5 minutes
        ]
        
        for key in expired_keys:
            del self.cache[key]
        
        if expired_keys:
            print(f"Cleaned up {len(expired_keys)} expired cache entries")