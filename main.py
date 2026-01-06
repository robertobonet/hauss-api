# main.py
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from models import (
    SearchItem,
    SearchMeta,
    SearchResponse,
    PropertyDetail,
    ResolveResponse,
)
from locations import suggest_locations
from easybroker_client import search_properties, get_property_detail
from config import get_settings

settings = get_settings()

app = FastAPI(
    title="Hauss API",
    description="API interna de Hauss.mx para búsquedas y propiedades",
    version="0.2.1",
)

# -------------------------------------------------------------------
# CORS: ajusta allow_origins para tus dominios reales si quieres
# -------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # p.ej. ["https://hauss.mx", "https://haussmx-d89fb1f9.base44.app"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# -------------------------------------------------------------------
# Healthcheck simple
# -------------------------------------------------------------------
@app.get("/")
def root():
    return {
        "ok": True,
        "message": "Hauss API is running",
        "version": "0.2.1",
    }


# -------------------------------------------------------------------
# 1) SUGERENCIAS DE UBICACIÓN
# -------------------------------------------------------------------
@app.get("/api/suggest/locations")
def api_suggest_locations(
    q: str = Query(..., min_length=1),
    state: Optional[str] = None,
    city: Optional[str] = None,
    limit: int = Query(10, ge=1, le=50),
):
    """
    Autocomplete de colonias / ubicaciones.
    Usa el catálogo interno (locations.py).
    """
    items = suggest_locations(q=q, state=state, city=city, limit=limit)
    # items normalmente son Pydantic models -> los pasamos a dict
    return {"ok": True, "items": [i.dict() for i in items]}


# -------------------------------------------------------------------
# 2) SEARCH PROPERTIES (MEJORADO, PERO SIN LOC NI .get())
# -------------------------------------------------------------------
@app.get("/api/search", response_model=SearchResponse)
def api_search(
    operation: str = Query(
        ...,
        pattern="^(buy|rent)$",
        description="buy | rent (se mapea a sale/rent en EasyBroker)",
    ),
    # De momento solo para tu UX / futuro, no se mandan todavía a EasyBroker
    state: Optional[str] = None,
    city: Optional[str] = None,
    neighborhood: Optional[str] = None,
    ln: Optional[str] = None,
    # Filtros de tipo de propiedad / estatus
    property_types: Optional[List[str]] = Query(
        None,
        description="Ej: Casa, Departamento, Local comercial",
    ),
    statuses: Optional[List[str]] = Query(
        None,
        description="Ej: published, not_published, archived",
    ),
    # Filtros por fecha de actualización
    updated_after: Optional[datetime] = Query(
        None,
        description="ISO8601, p.ej. 2024-01-01T00:00:00",
    ),
    updated_before: Optional[datetime] = Query(
        None,
        description="ISO8601, p.ej. 2024-12-31T23:59:59",
    ),
    # Filtros numéricos
    min_price: Optional[int] = Query(None, ge=0),
    max_price: Optional[int] = Query(None, ge=0),
    min_bedrooms: Optional[int] = Query(None, ge=0),
    min_bathrooms: Optional[int] = Query(None, ge=0),
    min_parking_spaces: Optional[int] = Query(None, ge=0),
    min_construction_size: Optional[float] = Query(None, ge=0),
    max_construction_size: Optional[float] = Query(None, ge=0),
    min_lot_size: Optional[float] = Query(None, ge=0),
    max_lot_size: Optional[float] = Query(None, ge=0),
    # Paginación
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=50),
):
    """
    Endpoint principal de búsqueda contra EasyBroker.
    Maneja errores de EasyBroker y formatos inesperados sin hacer 500.
    """

    updated_after_str = updated_after.isoformat() if updated_after else None
    updated_before_str = updated_before.isoformat() if updated_before else None

    # 1) Llamar a EasyBroker
    try:
        eb_data = search_properties(
            operation=operation,
            property_types=property_types,
            statuses=statuses,
            updated_after=updated_after_str,
            updated_before=updated_before_str,
            min_price=min_price,
            max_price=max_price,
            min_bedrooms=min_bedrooms,
            min_bathrooms=min_bathrooms,
            min_parking_spaces=min_parking_spaces,
            min_construction_size=min_construction_size,
            max_construction_size=max_construction_size,
            min_lot_size=min_lot_size,
            max_lot_size=max_lot_size,
            page=page,
            limit=limit,
        )
    except Exception as e:
        # Cualquier error directo de EasyBroker → 502 (Bad Gateway)
        raise HTTPException(
            status_code=502,
            detail=f"Error consultando EasyBroker: {e}",
        )

    # 2) Validar formato de respuesta
    if not isinstance(eb_data, dict):
        # No rompemos con 500, devolvemos error controlado
        raise HTTPException(
            status_code=502,
            detail=f"Respuesta inesperada de EasyBroker (tipo {type(eb_data).__name__})",
        )

    pagination = eb_data.get("pagination") or {}
    content = eb_data.get("content") or []

    if not isinstance(pagination, dict):
        pagination = {}
    if not isinstance(content, list):
        content = []

    # 3) Mapear propiedades a SearchItem
    items: List[SearchItem] = []
    for p in content:
        if not isinstance(p, dict):
            # Si por alguna razón viene algo raro, lo ignoramos
            continue

        loc = p.get("location") or {}
        if not isinstance(loc, dict):
            loc = {}

        title_image = p.get("title_image") or {}
        if not isinstance(title_image, dict):
            title_image = {}

        item = SearchItem(
            id=f"eb_{p.get('public_id')}",
            source="easybroker",
            easybroker_id=p.get("public_id"),
            url=p.get("public_url"),
            operation=p.get("operation_type") or "",
            title=p.get("title") or "",
            price=p.get("display_price"),
            currency="MXN",
            state=loc.get("state"),
            state_slug=None,
            city=loc.get("city"),
            city_slug=None,
            neighborhood=loc.get("neighborhood"),
            neighborhood_slug=None,
            ln=None,
            bedrooms=p.get("bedrooms"),
            bathrooms=p.get("bathrooms"),
            parking_spaces=p.get("parking_spaces"),
            construction_m2=p.get("construction_size"),
            land_m2=p.get("lot_size"),
            thumbnail_url=title_image.get("url"),
        )
        items.append(item)

    # 4) Meta de paginación segura
    meta = SearchMeta(
        total=pagination.get("total", len(items)),
        page=pagination.get("page", page),
        limit=pagination.get("limit", limit),
        has_more=pagination.get("next_page") is not None,
    )

    return SearchResponse(ok=True, meta=meta, items=items)

# -------------------------------------------------------------------
# 3) PROPERTY DETAIL
# -------------------------------------------------------------------
@app.get("/api/properties/{property_id}", response_model=PropertyDetail)
def api_property_detail(property_id: str):
    """
    Detalle de una propiedad individual (EasyBroker).
    property_id normalmente es el public_id de EasyBroker.
    """
    try:
        data = get_property_detail(property_id)
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Error consultando EasyBroker: {e}",
        )

    return PropertyDetail(ok=True, property=data)


# -------------------------------------------------------------------
# 4) RESOLVE URL HAUSS
# -------------------------------------------------------------------
@app.get("/api/resolve", response_model=ResolveResponse)
def api_resolve(
    ln: str = Query(...),
    state_slug: str = Query(...),
    city_slug: str = Query(...),
    borough_slug: Optional[str] = Query(None),
    operation: str = Query(..., pattern="^(buy|rent)$"),
):
    """
    Resolver a una URL de hauss.mx a partir de:
    - ln (código interno de ubicación)
    - state_slug, city_slug, borough_slug
    - operación (buy|rent)
    """

    if operation == "buy":
        base = "https://www.hauss.mx/properties"
    else:
        base = "https://www.hauss.mx/rentals"

    if borough_slug:
        url = f"{base}/mexico/{city_slug}/{borough_slug}?ln={ln}&sort_by=published_at-desc"
    else:
        # fallback por si algún caso solo tiene state_slug + city_slug
        url = f"{base}/mexico/{state_slug}/{city_slug}?ln={ln}&sort_by=published_at-desc"

    return ResolveResponse(ok=True, url=url)


