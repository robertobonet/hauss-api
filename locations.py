# locations.py
import json
from pathlib import Path
from typing import List, Optional

from models import LocationSuggestion

DATA_DIR = Path(__file__).parent / "data"


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_all_locations() -> List[LocationSuggestion]:
    items: List[LocationSuggestion] = []

    # CDMX
    cdmx_path = DATA_DIR / "cdmx_colonias.json"
    if cdmx_path.exists():
        cdmx_data = load_json(cdmx_path)
        for row in cdmx_data:
            items.append(
                LocationSuggestion(
                    kind="neighborhood",
                    displayLabel=row.get("label") or row.get("displayLabel") or "",
                    stateSlug="ciudad-de-mexico",
                    citySlug=row.get("citySlug", "ciudad-de-mexico"),
                    neighborhoodSlug=row.get("boroughSlug"),
                    ln=row.get("ln"),
                )
            )

    # Jalisco
    jalisco_path = DATA_DIR / "jalisco_colonias_fixed.json"
    if jalisco_path.exists():
        jal_data = load_json(jalisco_path)
        for row in jal_data:
            items.append(
                LocationSuggestion(
                    kind="neighborhood",
                    displayLabel=row.get("displayLabel") or "",
                    stateSlug=row.get("stateSlug") or "jalisco",
                    citySlug=row.get("citySlug") or "guadalajara",
                    neighborhoodSlug=row.get("neighborhoodSlug"),
                    ln=row.get("ln"),
                )
            )

    return items


ALL_LOCATIONS: List[LocationSuggestion] = load_all_locations()


def suggest_locations(
    q: str,
    state: Optional[str] = None,
    city: Optional[str] = None,
    limit: int = 10,
) -> List[LocationSuggestion]:
    q_lower = q.strip().lower()
    if not q_lower:
        return []

    results: List[LocationSuggestion] = []
    for loc in ALL_LOCATIONS:
        if state and loc.stateSlug != state:
            continue
        if city and loc.citySlug != city:
            continue

        if q_lower in (loc.displayLabel or "").lower():
            results.append(loc)
        elif loc.neighborhoodSlug and q_lower in loc.neighborhoodSlug.lower():
            results.append(loc)

        if len(results) >= limit:
            break

    return results

