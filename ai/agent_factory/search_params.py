"""Gooya property-search filters filled by the router LLM."""

from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field

_OPTIONS_DIR = Path(__file__).resolve().parent / "option_lists"
_CITY_OPTIONS = (_OPTIONS_DIR / "city_ids.txt").read_text(encoding="utf-8").strip()


class PropertySearchRequestParams(BaseModel):
    # Temporarily disabled — uncomment to restore free-text search.
    # q: Optional[str] = Field(
    #     None,
    #     description="Free-text search over title, address, or description",
    # )

    city: Optional[int] = Field(
        None,
        description=f"City ID. Options:\n{_CITY_OPTIONS}",
    )

    location: Optional[str] = Field(
        None,
        description="Persian neighborhood/area name as said by the user (not an ID)",
    )

    property_type: Optional[int] = Field(
        None,
        description=(
            "Property type ID. Options: "
            "1=apartment (آپارتمان), 2=garden (باغ), 3=villa-house (ویلایی), "
            "4=farmland, 5=residential land, 6=restaurant, 7=shop, 8=warehouse (سوله), "
            "9=whole building, 10=workshop, 102=villa (ویلا), 103=house, "
            "104=villa alt, 105=land, 106=other, 107=shop alt"
        ),
    )

    transaction_type: Optional[str] = Field(
        None,
        description=(
            "sale or rent. "
            "If rent: set budget with min_rent/max_rent and/or min_mortgage/max_mortgage only. "
            "Never set min_price/max_price for rentals."
        ),
    )

    min_price: Optional[int] = Field(
        None,
        description=(
            "Minimum purchase price (Toman). Use only when transaction_type=sale. "
            "For rent use min_rent / min_mortgage instead."
        ),
    )

    max_price: Optional[int] = Field(
        None,
        description=(
            "Maximum purchase price (Toman). Use only when transaction_type=sale. "
            "For rent use max_rent / max_mortgage instead."
        ),
    )

    min_mortgage: Optional[int] = Field(
        None,
        description=(
            "Minimum deposit / mortgage (رهن) in Toman. Rent only (transaction_type=rent)."
        ),
    )

    max_mortgage: Optional[int] = Field(
        None,
        description=(
            "Maximum deposit / mortgage (رهن) in Toman. Rent only. "
            "Only when the user explicitly caps رهن / ودیعه / رهن کامل. "
            "Do not use for vague «قیمت» or «زیر X میلیون» alone — that is max_rent."
        ),
    )

    min_rent: Optional[int] = Field(
        None,
        description=(
            "Minimum monthly rent (اجاره) in Toman. Rent only (transaction_type=rent)."
        ),
    )

    max_rent: Optional[int] = Field(
        None,
        description=(
            "Maximum monthly rent (اجاره) in Toman. Rent only. "
            "Use for اجاره caps and for ambiguous rental «قیمت» / «زیر X میلیون» "
            "when رهن was not mentioned. Do not use max_price."
        ),
    )

    min_measure: Optional[float] = Field(
        None,
        description="Minimum area in square meters",
    )

    max_measure: Optional[float] = Field(
        None,
        description="Maximum area in square meters",
    )

    rooms: Optional[int] = Field(
        None,
        description="Exact bedroom count",
    )

    min_rooms: Optional[int] = Field(
        None,
        description="Minimum bedroom count",
    )

    max_rooms: Optional[int] = Field(
        None,
        description="Maximum bedroom count",
    )

    min_year_built: Optional[int] = Field(
        None,
        description="Minimum year built",
    )

    max_year_built: Optional[int] = Field(
        None,
        description="Maximum year built",
    )

    floor: Optional[str] = Field(
        None,
        description='Floor, e.g. "3" only fill this with a number',
    )

    document_type: Optional[str] = Field(
        None,
        description="Deed / document type",
    )

    has_parking: Optional[bool] = Field(None, description="Has parking")
    has_storage: Optional[bool] = Field(None, description="Has storage room")
    has_elevator: Optional[bool] = Field(None, description="Has elevator")
    has_balcony: Optional[bool] = Field(None, description="Has balcony")
    has_pool: Optional[bool] = Field(None, description="Has pool")
    has_jacuzzi: Optional[bool] = Field(None, description="Has jacuzzi")
    has_sauna: Optional[bool] = Field(None, description="Has sauna")
    has_security: Optional[bool] = Field(None, description="Has security / guard")
    has_janitor: Optional[bool] = Field(None, description="Has janitor")
    has_conference_hall: Optional[bool] = Field(None, description="Has conference hall")
    has_gas: Optional[bool] = Field(None, description="Has gas")
    has_electricity: Optional[bool] = Field(None, description="Has electricity")
    has_water: Optional[bool] = Field(None, description="Has water")
    has_phone: Optional[bool] = Field(None, description="Has phone line")
    has_wastewater: Optional[bool] = Field(None, description="Has wastewater")
    has_license: Optional[bool] = Field(None, description="Has building permit")
    double_glazed_windows: Optional[bool] = Field(None, description="Double-glazed windows")
    sound_insulation: Optional[bool] = Field(None, description="Sound insulation")
    has_well: Optional[bool] = Field(None, description="Has well")
    agreed_price: Optional[bool] = Field(None, description="Price by agreement")
    urgent: Optional[bool] = Field(None, description="Urgent listing")
    under_price: Optional[bool] = Field(None, description="Below market price")
    exchange: Optional[bool] = Field(None, description="Open to exchange")
    display_in_home: Optional[bool] = Field(None, description="Featured on homepage")

    page: Optional[int] = Field(
        1,
        description="Results page number (default 1)",
    )

    page_size: Optional[int] = Field(
        5,
        description="Results per page (agent default 5, API max 100)",
    )

    sort_by: Optional[str] = Field(
        "-created_at",
        description="Sort: created_at, -created_at, price, -price, measure, -measure, _score",
    )
