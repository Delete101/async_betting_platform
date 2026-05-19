from fastapi import HTTPException, status

from app.core.config import settings
from app.core.redis import redis_client


async def check_rate_limit(key: str) -> None:
    window = settings.rate_limit_window_seconds
    limit = settings.rate_limit_bets_per_window
    redis_key = f'ratelimit:{key}:{window}'

    current = await redis_client.incr(redis_key)
    if current == 1:
        await redis_client.expire(redis_key, window)

    if current > limit:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail='too many requests')
