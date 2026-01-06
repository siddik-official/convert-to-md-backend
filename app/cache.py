"""
In-memory cache for storing conversion results.
Implements TTL-based expiration.
"""
from datetime import datetime, timedelta
from typing import Dict, Optional
from dataclasses import dataclass
import threading


@dataclass
class CacheEntry:
    """Represents a cached conversion result."""
    conversion_id: str
    original_filename: str
    markdown_text: str
    created_at: datetime


class InMemoryCache:
    """Thread-safe in-memory cache with TTL support."""
    
    def __init__(self, ttl_minutes: int = 60):
        """
        Initialize the cache.
        
        Args:
            ttl_minutes: Time-to-live for cache entries in minutes
        """
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = threading.Lock()
        self.ttl = timedelta(minutes=ttl_minutes)
    
    def set(self, conversion_id: str, filename: str, markdown: str) -> None:
        """
        Store a conversion result in cache.
        
        Args:
            conversion_id: Unique identifier for the conversion
            filename: Original filename
            markdown: Converted markdown text
        """
        with self._lock:
            entry = CacheEntry(
                conversion_id=conversion_id,
                original_filename=filename,
                markdown_text=markdown,
                created_at=datetime.now()
            )
            self._cache[conversion_id] = entry
            self._cleanup_expired()
    
    def get(self, conversion_id: str) -> Optional[CacheEntry]:
        """
        Retrieve a conversion result from cache.
        
        Args:
            conversion_id: Unique identifier for the conversion
            
        Returns:
            CacheEntry if found and not expired, None otherwise
        """
        with self._lock:
            self._cleanup_expired()
            entry = self._cache.get(conversion_id)
            
            if entry and self._is_expired(entry):
                del self._cache[conversion_id]
                return None
            
            return entry
    
    def _is_expired(self, entry: CacheEntry) -> bool:
        """Check if a cache entry has expired."""
        return datetime.now() - entry.created_at > self.ttl
    
    def _cleanup_expired(self) -> None:
        """Remove all expired entries from cache."""
        expired_keys = [
            key for key, entry in self._cache.items()
            if self._is_expired(entry)
        ]
        for key in expired_keys:
            del self._cache[key]
    
    def size(self) -> int:
        """Return the number of entries in cache."""
        with self._lock:
            self._cleanup_expired()
            return len(self._cache)


# Global cache instance
cache = InMemoryCache(ttl_minutes=60)
