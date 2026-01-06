# easybroker_client.py
from typing import Dict, Any, List, Optional
import requests

from config import get_settings

settings = get_settings()


def _headers() -> Dict[str, str]:
    return {
        "X-Authorization": settings.EASYBROKER_API_KEY,
        "Country-Code": settings.COUNTRY_CODE,
        "accept": "application/json",
    }


def search_properties(
    *,
    operation: Optional[str] = None,               # "buy" | "rent"
    property_types: Optional[List[str]] = None,    # search[property_types][]
    statuses: Optional[List[str]] = None,          # search[statuses][]
    updated_after: Optional[str] = None,           # ISO8601
    updated_before: Optional[str] = None,          # ISO8601
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
    min_bedrooms: Optional[int] = None,
    min_bathrooms: Optional[int] = None,
    min_parking_spaces: Optional[int] = None,
    min_construction_size: Optional[float] = None,
    max_construction_size: Optional[float] = None,
    min_lot_size: Optional[float] = None,
    max_lot_size: Optional[float] = None,
    page: int = 1,
    limit: int = 10,
) -> Dict[str, Any]:
    """
    Wrapper del endpoint GET /v1/properties de EasyBroker,
    usando los filtros principales via search[...].
    """
    url = f"{settings.EASYBROKER_BASE_URL}/properties"

    params: Dict[str, Any] = {
        "page": page,
        "limit": min(limit, settings.MAX_LIMIT),
    }

    # Listas: property_types & statuses
    if property_types:
        params["search[property_types][]"] = property_types

    if statuses:
        params["search[statuses][]"] = statuses

    # Filtros escalares
    search: Dict[str, Any] = {}

    if operation:
        if operation == "buy":
            search["operation_type"] = "sale"
        elif operation == "rent":
            search["operation_type"] = "rent"

    if updated_after:
        search["updated_after"] = updated_after
    if updated_before:
        search["updated_before"] = updated_before

    if min_price is not None:
        search["min_price"] = min_price
    if max_price is not None:
        search["max_price"] = max_price

    if min_bedrooms is not None:
        search["min_bedrooms"] = min_bedrooms
    if min_bathrooms is not None:
        search["min_bathrooms"] = min_bathrooms
    if min_parking_spaces is not None:
        search["min_parking_spaces"] = min_parking_spaces

    if min_construction_size is not None:
        search["min_construction_size"] = min_construction_size
    if max_construction_size is not None:
        search["max_construction_size"] = max_construction_size

    if min_lot_size is not None:
        search["min_lot_size"] = min_lot_size
    if max_lot_size is not None:
        search["max_lot_size"] = max_lot_size

    for key, val in search.items():
        params[f"search[{key}]"] = val

    resp = requests.get(url, headers=_headers(), params=params, timeout=20)
    resp.raise_for_status()
    return resp.json()


def get_property_detail(property_id: str) -> Dict[str, Any]:
    """
    GET /v1/properties/{property_id}
    """
    url = f"{settings.EASYBROKER_BASE_URL}/properties/{property_id}"
    resp = requests.get(url, headers=_headers(), timeout=20)
    resp.raise_for_status()
    return resp.json()

