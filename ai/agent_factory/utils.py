"""Formatting helpers for property search tool results."""

_FACILITY_FIELDS = {
    "has_parking": "پارکینگ",
    "has_storage": "انباری",
    "has_elevator": "آسانسور",
    "has_balcony": "بالکن",
    "has_pool": "استخر",
    "has_jacuzzi": "جکوزی",
    "has_sauna": "سونا",
    "has_security": "نگهبانی",
    "has_janitor": "سرایداری",
    "has_conference_hall": "سالن کنفرانس",
    "has_gas": "گاز",
    "has_electricity": "برق",
    "has_water": "آب",
    "has_phone": "تلفن",
    "has_wastewater": "فاضلاب",
    "has_license": "پروانه ساخت",
    "double_glazed_windows": "پنجره دوجداره",
    "sound_insulation": "عایق صدا",
    "has_well": "چاه",
}


def format_facilities(property_data: dict) -> str | None:
    facilities = [
        label
        for field, label in _FACILITY_FIELDS.items()
        if property_data.get(field)
    ]
    return "، ".join(facilities) if facilities else None


def format_floor(value) -> str | None:
    if value is None:
        return None
    return str(value)


def format_price_value(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, str) and not value.strip():
        return None
    try:
        if int(value) == 0:
            return None
    except (TypeError, ValueError):
        pass
    return str(value)
