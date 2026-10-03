"""Bounded public-catalog cache. Redis shares entries across replicas; failures fall back to SQL."""

import hashlib
import json
import threading
import time
from collections import OrderedDict
from redis import Redis, RedisError
from .config import settings
from .observability import event


class CatalogCache:
    def __init__(self):
        self.local = OrderedDict()
        self.lock = threading.Lock()
        self.generation = 0
        self.redis = None

    def client(self):
        if self.redis is None:
            self.redis = Redis.from_url(
                settings.redis_url, socket_connect_timeout=1, socket_timeout=1, decode_responses=True
            )
        return self.redis

    def get_or_load(self, filters, loader):
        ttl = settings.catalog_cache_seconds
        if not ttl or settings.testing:
            return loader(), "bypass"
        key = hashlib.sha256(json.dumps(filters, sort_keys=True).encode()).hexdigest()
        if settings.queue_mode == "celery":
            try:
                client = self.client()
                generation = client.get("catalog:v4.1:generation") or "0"
                key = f"catalog:v4.1:{generation}:{key}"
                cached = client.get(key)
                if cached:
                    return json.loads(cached), "hit"
            except (RedisError, ValueError):
                return loader(), "bypass"
            data = loader()
            try:
                client.setex(key, ttl, json.dumps(data))
            except RedisError:
                pass
            return data, "miss"
        with self.lock:
            generation = self.generation
            cached = self.local.get(key)
            if cached and cached[0] > time.monotonic():
                self.local.move_to_end(key)
                return json.loads(cached[1]), "hit"
        data = loader()
        with self.lock:
            if generation == self.generation:
                self.local[key] = (time.monotonic() + ttl, json.dumps(data))
                self.local.move_to_end(key)
                while len(self.local) > 128:
                    self.local.popitem(last=False)
        return data, "miss"

    def invalidate(self):
        with self.lock:
            self.generation += 1
            self.local.clear()
        if settings.queue_mode == "celery":
            try:
                self.client().incr("catalog:v4.1:generation")
            except RedisError:
                event("catalog_invalidation_deferred", max_stale_seconds=settings.catalog_cache_seconds)


catalog_cache = CatalogCache()
