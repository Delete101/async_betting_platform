from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, create_refresh_token, sha256_text
from app.models import RefreshSession
from app.schemas.auth import TokenResponse


async def issue_tokens(
    session: AsyncSession,
    user_id: str,
    fingerprint: str | None,
    ip: str | None,
) -> TokenResponse:
    access_token = create_access_token(user_id)
    refresh_token, expires_at, jti = create_refresh_token(user_id)

    token_hash = sha256_text(refresh_token)
    refresh_session = RefreshSession(
        user_id=user_id,
        refresh_token_hash=token_hash,
        jti=jti,
        fingerprint=fingerprint,
        ip=ip,
        expires_at=expires_at,
    )
    session.add(refresh_session)
    await session.flush()

    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


async def revoke_refresh_token(session: AsyncSession, refresh_token: str) -> None:
    token_hash = sha256_text(refresh_token)
    db_token = await session.scalar(select(RefreshSession).where(RefreshSession.refresh_token_hash == token_hash))
    if db_token:
        db_token.revoked_at = datetime.now(timezone.utc)
