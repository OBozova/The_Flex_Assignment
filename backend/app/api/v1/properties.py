from fastapi import APIRouter, Depends
from typing import Dict, Any, Optional
from app.core.auth import authenticate_request as get_current_user

router = APIRouter()

# Fallback data (mirrors database/seed.sql) used only if the DB is unreachable,
# keyed by tenant so it can't leak another tenant's properties.
_MOCK_PROPERTIES_BY_TENANT = {
    'tenant-a': [
        {'id': 'prop-001', 'name': 'Beach House Alpha', 'timezone': 'Europe/Paris'},
        {'id': 'prop-002', 'name': 'City Apartment Downtown', 'timezone': 'Europe/Paris'},
        {'id': 'prop-003', 'name': 'Country Villa Estate', 'timezone': 'Europe/Paris'},
    ],
    'tenant-b': [
        {'id': 'prop-001', 'name': 'Mountain Lodge Beta', 'timezone': 'America/New_York'},
        {'id': 'prop-004', 'name': 'Lakeside Cottage', 'timezone': 'America/New_York'},
        {'id': 'prop-005', 'name': 'Urban Loft Modern', 'timezone': 'America/New_York'},
    ],
}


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

            if db_pool.session_factory:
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
            else:
                raise Exception("Database pool not available")
        except Exception:
            items = list(_MOCK_PROPERTIES_BY_TENANT.get(tenant_id, []))

    if search:
        needle = search.lower()
        items = [p for p in items if needle in p["name"].lower()]

    total = len(items)
    start = (page - 1) * page_size
    paged = items[start:start + page_size]

    return {"items": paged, "total": total}
