import logging
import json
from aiohttp import web
from sqlalchemy import select, func
from database.db import async_session
from database.models import User, Generation, Payment
from config import ADMIN_ID, GENERATED_DIR
from pathlib import Path

logger = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent / "templates"
STATIC_DIR = Path(__file__).parent / "static"
GENERATED_PATH = Path(GENERATED_DIR)


def create_webapp() -> web.Application:
    app = web.Application()

    # Статические файлы
    app.router.add_static("/static/", path=str(STATIC_DIR), name="static")
    app.router.add_static("/generated/", path=str(GENERATED_PATH), name="generated")

    # HTML страницы
    app.router.add_get("/", index_page)
    app.router.add_get("/admin.html", admin_page)
    app.router.add_get("/gallery.html", gallery_page)

    # API
    app.router.add_get("/api/user/{tg_id}", api_user)
    app.router.add_get("/api/user/{tg_id}/generations", api_user_generations)
    app.router.add_get("/api/admin/stats", api_admin_stats)
    app.router.add_get("/api/admin/users", api_admin_users)

    return app


# ── Страницы ──────────────────────────────────────────────────
async def index_page(request: web.Request) -> web.Response:
    html = (TEMPLATES_DIR / "index.html").read_text(encoding="utf-8")
    return web.Response(text=html, content_type="text/html")


async def admin_page(request: web.Request) -> web.Response:
    html = (TEMPLATES_DIR / "admin.html").read_text(encoding="utf-8")
    return web.Response(text=html, content_type="text/html")


async def gallery_page(request: web.Request) -> web.Response:
    html = (TEMPLATES_DIR / "gallery.html").read_text(encoding="utf-8")
    return web.Response(text=html, content_type="text/html")


# ── API ───────────────────────────────────────────────────────
async def api_user(request: web.Request) -> web.Response:
    tg_id = int(request.match_info["tg_id"])

    async with async_session() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == tg_id)
        )
        user = result.scalar_one_or_none()

    if not user:
        return web.json_response({"error": "User not found"}, status=404)

    return web.json_response({
        "telegram_id": user.telegram_id,
        "username": user.username,
        "first_name": user.first_name,
        "balance": user.balance,
        "is_premium": user.premium_active,
        "premium_until": user.premium_until.isoformat() if user.premium_until else None,
        "total_generations": user.total_generations,
        "total_spent_stars": user.total_spent_stars,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    })


async def api_user_generations(request: web.Request) -> web.Response:
    tg_id = int(request.match_info["tg_id"])
    page = int(request.query.get("page", 0))
    per_page = int(request.query.get("per_page", 20))

    async with async_session() as session:
        user_result = await session.execute(
            select(User).where(User.telegram_id == tg_id)
        )
        user = user_result.scalar_one_or_none()

        if not user:
            return web.json_response({"error": "User not found"}, status=404)

        count_result = await session.execute(
            select(func.count(Generation.id)).where(Generation.user_id == user.id)
        )
        total = count_result.scalar() or 0

        gen_result = await session.execute(
            select(Generation)
            .where(Generation.user_id == user.id)
            .order_by(Generation.created_at.desc())
            .offset(page * per_page)
            .limit(per_page)
        )
        generations = gen_result.scalars().all()

    items = []
    for g in generations:
        items.append({
            "id": g.id,
            "prompt": g.prompt,
            "image_path": g.image_path,
            "created_at": g.created_at.isoformat() if g.created_at else None,
        })

    return web.json_response({
        "total": total,
        "page": page,
        "per_page": per_page,
        "items": items,
    })


async def api_admin_stats(request: web.Request) -> web.Response:
    async with async_session() as session:
        users_count = (await session.execute(
            select(func.count(User.id))
        )).scalar() or 0

        premium_count = (await session.execute(
            select(func.count(User.id)).where(User.is_premium == True)
        )).scalar() or 0

        gen_count = (await session.execute(
            select(func.count(Generation.id))
        )).scalar() or 0

        total_stars = (await session.execute(
            select(func.sum(Payment.amount_stars))
        )).scalar() or 0

        payments_count = (await session.execute(
            select(func.count(Payment.id))
        )).scalar() or 0

    return web.json_response({
        "users": users_count,
        "premium_users": premium_count,
        "generations": gen_count,
        "total_stars": total_stars,
        "payments": payments_count,
    })


async def api_admin_users(request: web.Request) -> web.Response:
    page = int(request.query.get("page", 0))
    per_page = int(request.query.get("per_page", 50))

    async with async_session() as session:
        count_result = await session.execute(select(func.count(User.id)))
        total = count_result.scalar() or 0

        result = await session.execute(
            select(User)
            .order_by(User.created_at.desc())
            .offset(page * per_page)
            .limit(per_page)
        )
        users = result.scalars().all()

    items = []
    for u in users:
        items.append({
            "telegram_id": u.telegram_id,
            "username": u.username,
            "first_name": u.first_name,
            "balance": u.balance,
            "is_premium": u.premium_active,
            "total_generations": u.total_generations,
            "total_spent_stars": u.total_spent_stars,
            "is_banned": u.is_banned,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        })

    return web.json_response({
        "total": total,
        "page": page,
        "per_page": per_page,
        "items": items,
    })
