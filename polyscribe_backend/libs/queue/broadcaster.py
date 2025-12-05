import redis.asyncio as redis
import json
from polyscribe_backend.config.settings import settings

class ProgressBroadcaster:
    """Helper to publish progress updates to Redis."""
    def __init__(self, sync_mode=False):
        # Workers are sync, API is async. We handle both.
        if sync_mode:
            import redis as sync_redis
            self.redis = sync_redis.from_url(settings.REDIS_URL)
        else:
            self.redis = redis.from_url(settings.REDIS_URL, decode_responses=True)

    def publish_progress(self, job_id: str, percent: int, message: str):
        """Used by Worker (Sync)"""
        channel = f"job_progress:{job_id}"
        data = json.dumps({"percent": percent, "message": message})
        self.redis.publish(channel, data)

    async def subscribe(self, job_id: str):
        """Used by API (Async) to yield messages to WebSocket"""
        pubsub = self.redis.pubsub()
        channel = f"job_progress:{job_id}"
        await pubsub.subscribe(channel)
        
        async for message in pubsub.listen():
            if message["type"] == "message":
                yield message["data"]