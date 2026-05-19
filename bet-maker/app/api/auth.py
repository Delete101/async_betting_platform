from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user
from app.core.security import TokenError, decode_token, hash_password, sha256_text, verify_password
from app.db.session import get_session
from app.models import LimitProfile, RefreshSession, User, UserLimitBinding, UserStatus, Wallet
from app.schemas.auth import LoginRequest, RefreshRequest, RegisterRequest, TokenResponse
from app.services.tokens import issue_tokens, revoke_refresh_token

router = APIRouter(prefix='/auth', tags=['auth'])


@router.post('/register', response_model=TokenResponse, status_code=201)
async def register(
    payload: RegisterRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    email = payload.email.lower()
    exists = await session.scalar(select(User).where(User.email == email))
    if exists:
        raise HTTPException(status_code=409, detail='email already exists')

    default_profile = await session.scalar(select(LimitProfile).where(LimitProfile.name == 'default'))
    if not default_profile:
        raise HTTPException(status_code=500, detail='default limit profile is missing')

    user = User(email=email, password_hash=hash_password(payload.password), status=UserStatus.active)
    session.add(user)
    await session.flush()

    session.add(Wallet(user_id=user.id, currency='USD'))
    session.add(UserLimitBinding(user_id=user.id, profile_id=default_profile.id, overrides=None))

    tokens = await issue_tokens(
        session=session,
        user_id=str(user.id),
        fingerprint=None,
        ip=request.client.host if request.client else None,
    )
    await session.commit()
    return tokens


@router.post('/login', response_model=TokenResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    email = payload.email.lower()
    user = await session.scalar(select(User).where(User.email == email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='invalid credentials')
    if user.status != UserStatus.active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='user is not active')

    tokens = await issue_tokens(
        session=session,
        user_id=str(user.id),
        fingerprint=payload.fingerprint,
        ip=request.client.host if request.client else None,
    )
    await session.commit()
    return tokens


@router.post('/refresh', response_model=TokenResponse)
async def refresh_token(
    payload: RefreshRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    try:
        decoded = decode_token(payload.refresh_token, expected_type='refresh')
    except TokenError as exc:
        raise HTTPException(status_code=401, detail='invalid refresh token') from exc

    token_hash = sha256_text(payload.refresh_token)
    refresh_session = await session.scalar(
        select(RefreshSession).where(RefreshSession.refresh_token_hash == token_hash)
    )
    if not refresh_session:
        raise HTTPException(status_code=401, detail='refresh session not found')

    if refresh_session.revoked_at is not None or refresh_session.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail='refresh session is expired or revoked')

    if refresh_session.jti != decoded.get('jti'):
        raise HTTPException(status_code=401, detail='refresh token mismatch')

    user = await session.scalar(select(User).where(User.id == refresh_session.user_id))
    if not user or user.status != UserStatus.active:
        raise HTTPException(status_code=403, detail='user not active')

    refresh_session.revoked_at = datetime.now(timezone.utc)
    tokens = await issue_tokens(
        session=session,
        user_id=str(user.id),
        fingerprint=payload.fingerprint,
        ip=request.client.host if request.client else None,
    )
    await session.commit()
    return tokens


@router.post('/logout', status_code=204)
async def logout(payload: RefreshRequest, session: AsyncSession = Depends(get_session)) -> None:
    await revoke_refresh_token(session, payload.refresh_token)
    await session.commit()


@router.get('/me')
async def me(current_user: User = Depends(get_current_user)) -> dict[str, str]:
    return {'user_id': str(current_user.id), 'email': current_user.email, 'status': current_user.status.value}
