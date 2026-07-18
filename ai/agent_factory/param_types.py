from pydantic import BaseModel, Field
from typing import Optional, Literal

#response params
class NormalResponse(BaseModel):
    """Use for every final response. After search_properties, write only explanation here."""
    explanation: str = Field(
        description="توضیحات کامل جواب کاربر را اینجا برگردان"
    )


class PropertySearchSummary(BaseModel):
    """Brief tool result for the model after a property search."""
    count: int
    titles: list[str]

class PropertySearchResponseParams(BaseModel):
    """use this response format only when you wanna return a list of property to user"""

    title : str = Field(
        description= "عنوان ملک"
    )

    image_url: str = Field(
        description= "آدرس عکس برای نمایش در فرانت"
    )

    price: Optional[str] = Field(
        None,
        description= "قیمت ملک برای خرید"
    )

    mortgage: Optional[str] = Field(
        None,
        description= "قیمت رهن"
    )

    rent: Optional[str] = Field(
        None,
        description= "قیمت اجاره"
    )

    measure: Optional[float] = Field(
        description= "متراژ ملک"
    )

    rooms: Optional[int] = Field(
        description=  "تعداد اتاق خواب ها"
    )

    floor: Optional[str] = Field(
        None,
        description="طبقه ملک؛ مثلاً «۳ از ۴» یا «همکف»"
    )

    location: Optional[str] = Field(
        None,
        description="محلی که ملک در آن واقع شده"
    )

    facilities: Optional[str] = Field(
        None,
        description="امکانات اضافی ملک مثل پارکینگ و انباری و آسانسور و غیره"
    )

    agent:  Optional[str] = Field(
        description= "نماینده و مشاور ملک مربوطه"
    )

    agent_phonenumber: Optional[str] = Field(
        description= "شماره تماس نماینده و مشاور ملک مربوطه"
    )

    summary: Optional[str] = Field(
        description= "خلاصه کوتاه درباره ویژگی های ملک"
    )

    property_url: str = Field(
        description= "url ملک مربوطه"
    )
    

class PropertySearchFinalResponse(BaseModel):
    properties: list[PropertySearchResponseParams]
    explanation: Optional[str] = Field(
        default=None,
        description="سوالاتی که از کاربر میتوان درباره ویژگی های ملک های موردنظر پرسید تا سرچ دقیقتری انجام داد"
    )

class RetrievedContext(BaseModel):
    contexts: list[str]
    done: bool = True

# request params
class PropertySearchRequestParams(BaseModel):

    q: Optional[str] = Field(
        None,
        description="Free-text search over title, address, or description",
    )

    city: Optional[int] = Field(
        None,
        description="City ID",
    )

    location: Optional[int] = Field(
        None,
        description="Neighborhood / area ID",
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
            "Use when the user caps the deposit (e.g. رهن under 30M)."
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
            "Use when the user caps rent (e.g. اجاره under 30M). Do not use max_price."
        ),
    )

    min_price_per_meter: Optional[int] = Field(
        None,
        description="Minimum price per square meter (Toman)",
    )

    max_price_per_meter: Optional[int] = Field(
        None,
        description="Maximum price per square meter (Toman)",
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
        description='Floor, e.g. "3" or "ground floor"',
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

class ContextNameParams(BaseModel):
    collection_name: Literal["FAQ"]
