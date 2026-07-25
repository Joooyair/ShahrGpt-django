"""Persian location name → Gooya location_id (+ city when unique)."""

from pathlib import Path

_TRANS = str.maketrans({"ي": "ی", "ك": "ک", "\u200c": ""})
_BY_NAME: dict[str, list[tuple[int, int]]] = {}
_BY_CITY: dict[int, dict[str, int]] = {}

_city: int | None = None
for _raw in (Path(__file__).parent / "option_lists/location_ids.txt").read_text(
    encoding="utf-8"
).splitlines():
    line = _raw.strip()
    if not line:
        continue
    if "(city=" in line and line.endswith("):"):
        _city = int(line.rsplit("(city=", 1)[1][:-2])
        continue
    if _city is None or "=" not in line:
        continue
    lid_s, name = line.split("=", 1)
    key = " ".join(name.strip().translate(_TRANS).split())
    lid = int(lid_s)
    _BY_NAME.setdefault(key, []).append((lid, _city))
    _BY_CITY.setdefault(_city, {})[key] = lid


def resolve_location_id(
    location: str | int | None, city_id: int | None = None
) -> tuple[int | None, int | None]:
    if location is None:
        return None, city_id
    if isinstance(location, int):
        return location, city_id
    text = str(location).strip()
    if not text:
        return None, city_id
    if text.isdigit():
        return int(text), city_id

    key = " ".join(text.translate(_TRANS).split())
    if city_id is not None and (lid := _BY_CITY.get(city_id, {}).get(key)) is not None:
        return lid, city_id
    hits = _BY_NAME.get(key, [])
    if len(hits) == 1:
        lid, cid = hits[0]
        return lid, city_id if city_id is not None else cid
    return None, city_id
