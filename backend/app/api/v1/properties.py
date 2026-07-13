from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, Any, Optional
from app.core.auth import authenticate_request as get_current_user

router = APIRouter()


@router.get("/properties")
async def list_properties(
    search: Optional[str] = None,
    page: int = 1,
    page_size: int = 1000,
    current_user=Depends(get_current_user),
) -> Dict[str, Any]:
    tenant_id = getattr(current_user, "tenant_id", None)

    items = []
    if tenant_id:
        try:
            from app.core.database_pool import DatabasePool
            from sqlalchemy import text

            db_pool = DatabasePool()
            await db_pool.initialize()

            if not db_pool.session_factory:
                raise Exception("Database pool not available")

            async with db_pool.get_session() as session:
                query = text("""
                    SELECT id, name, timezone
                    FROM properties
                    WHERE tenant_id = :tenant_id
                    ORDER BY name
                """)
                result = await session.execute(query, {"tenant_id": tenant_id})
                items = [
                    {"id": row.id, "name": row.name, "timezone": row.timezone}
                    for row in result.fetchall()
                ]
        except Exception:
            raise HTTPException(status_code=503, detail="Unable to load properties. Please try again later.")

    if search:
        needle = search.lower()
        items = [p for p in items if needle in p["name"].lower()]

    total = len(items)
    start = (page - 1) * page_size
    paged = items[start:start + page_size]

    return {"items": paged, "total": total}
