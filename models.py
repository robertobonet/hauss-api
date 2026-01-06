from typing import List, Optional
from pydantic import BaseModel


class LocationSuggestion(BaseModel):
    kind: str  # "neighborhood" | "city" | "state"
    displayLabel: str
    stateSlug: Optional[str] = None
    citySlug: Optional[str] = None
    neighborhoodSlug: Optional[str] = None
    ln: Optional[str] = None


class SearchItem(BaseModel):
    id: str
    source: str
    easybroker_id: Optional[str] = None
    url: Optional[str] = None
    operation: str
    title: str
    price: Optional[int] = None
    currency: Optional[str] = None

    state: Optional[str] = None
    state_slug: Optional[str] = None
    city: Optional[str] = None
    city_slug: Optional[str] = None
    neighborhood: Optional[str] = None
    neighborhood_slug: Optional[str] = None
    ln: Optional[str] = None

    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    parking_spaces: Optional[int] = None
    construction_m2: Optional[float] = None
    land_m2: Optional[float] = None

    thumbnail_url: Optional[str] = None


class SearchMeta(BaseModel):
    total: int
    page: int
    limit: int
    has_more: bool


class SearchResponse(BaseModel):
    ok: bool
    meta: SearchMeta
    items: List[SearchItem]


class PropertyDetail(BaseModel):
    ok: bool
    property: dict  # puedes tiparlo más adelante


class ResolveResponse(BaseModel):
    ok: bool
    url: str

