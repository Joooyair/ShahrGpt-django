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
        description="عبارت جستجوی متنی برای جستجو در عنوان، آدرس یا توضیحات ملک"
    )

    city: Optional[int] = Field(
        None,
        description="شناسه (ID) شهر"
    )

    location: Optional[int] = Field(
        None,
        description="شناسه (ID) منطقه"
    )

    property_type: Optional[int] = Field(
        None,
        description=(
            "نوع ملک؛ مقدار id را ارسال کن. گزینه‌ها: "
            "1=آپارتمان، 2=باغ، 3=ویلایی، 4=زمین مزروعی، 5=زمین مسکونی، "
            "6=سفره خانه و رستوران، 7=مغازه (تجاری)، 8=سوله، 9=دربستی، "
            "10=کارگاه صنعتی، 102=ویلا، 103=خانه، 104=ویللا، 105=زمین، "
            "106=سایر، 107=مغازه"
        )
    )

    transaction_type: Optional[str] = Field(
        None,
        description="نوع معامله ملک: sale برای فروش یا rent برای اجاره"
    )

    min_price: Optional[int] = Field(
        None,
        description="حداقل قیمت ملک"
    )

    max_price: Optional[int] = Field(
        None,
        description="حداکثر قیمت ملک"
    )

    min_mortgage: Optional[int] = Field(
        None,
        description="حداقل رهن (ودیعه)"
    )

    max_mortgage: Optional[int] = Field(
        None,
        description="حداکثر رهن (ودیعه)"
    )

    min_rent: Optional[int] = Field(
        None,
        description="حداقل اجاره"
    )

    max_rent: Optional[int] = Field(
        None,
        description="حداکثر اجاره"
    )

    min_price_per_meter: Optional[int] = Field(
        None,
        description="حداقل قیمت هر متر"
    )

    max_price_per_meter: Optional[int] = Field(
        None,
        description="حداکثر قیمت هر متر"
    )

    min_measure: Optional[float] = Field(
        None,
        description="حداقل متراژ ملک به متر مربع"
    )

    max_measure: Optional[float] = Field(
        None,
        description="حداکثر متراژ ملک به متر مربع"
    )

    rooms: Optional[int] = Field(
        None,
        description="تعداد دقیق اتاق خواب"
    )

    min_rooms: Optional[int] = Field(
        None,
        description="حداقل تعداد اتاق خواب"
    )

    max_rooms: Optional[int] = Field(
        None,
        description="حداکثر تعداد اتاق خواب"
    )

    min_year_built: Optional[int] = Field(
        None,
        description="حداقل سال ساخت ملک"
    )

    max_year_built: Optional[int] = Field(
        None,
        description="حداکثر سال ساخت ملک"
    )

    floor: Optional[str] = Field(
        None,
        description="طبقه ملک؛ مثلاً «۳» یا «همکف»"
    )

    document_type: Optional[str] = Field(
        None,
        description="نوع سند ملک"
    )

    has_parking: Optional[bool] = Field(
        None,
        description="پارکینگ"
    )

    has_storage: Optional[bool] = Field(
        None,
        description="انباری"
    )

    has_elevator: Optional[bool] = Field(
        None,
        description="آسانسور"
    )

    has_balcony: Optional[bool] = Field(
        None,
        description="بالکن"
    )

    has_pool: Optional[bool] = Field(
        None,
        description="استخر"
    )

    has_jacuzzi: Optional[bool] = Field(
        None,
        description="جکوزی"
    )

    has_sauna: Optional[bool] = Field(
        None,
        description="سونا"
    )

    has_security: Optional[bool] = Field(
        None,
        description="نگهبانی"
    )

    has_janitor: Optional[bool] = Field(
        None,
        description="سرایدار"
    )

    has_conference_hall: Optional[bool] = Field(
        None,
        description="سالن اجتماعات"
    )

    has_gas: Optional[bool] = Field(
        None,
        description="گاز"
    )

    has_electricity: Optional[bool] = Field(
        None,
        description="برق"
    )

    has_water: Optional[bool] = Field(
        None,
        description="آب"
    )

    has_phone: Optional[bool] = Field(
        None,
        description="تلفن"
    )

    has_wastewater: Optional[bool] = Field(
        None,
        description="فاضلاب"
    )

    has_license: Optional[bool] = Field(
        None,
        description="دارای جواز"
    )

    double_glazed_windows: Optional[bool] = Field(
        None,
        description="پنجره دو جداره"
    )

    sound_insulation: Optional[bool] = Field(
        None,
        description="عایق صدا"
    )

    has_well: Optional[bool] = Field(
        None,
        description="چاه"
    )

    agreed_price: Optional[bool] = Field(
        None,
        description="قیمت توافقی"
    )

    urgent: Optional[bool] = Field(
        None,
        description="آگهی فوری"
    )

    under_price: Optional[bool] = Field(
        None,
        description="زیر قیمت بازار"
    )

    exchange: Optional[bool] = Field(
        None,
        description="قابل معاوضه"
    )

    display_in_home: Optional[bool] = Field(
        None,
        description="نمایش در صفحه اصلی"
    )

    page: Optional[int] = Field(
        1,
        description="شماره صفحه نتایج (پیش‌فرض: 1)"
    )

    page_size: Optional[int] = Field(
        5,
        description="تعداد نتایج در هر صفحه (پیش‌فرض عامل: 5، حداکثر API: 100)"
    )

    sort_by: Optional[str] = Field(
        "-created_at",
        description="مرتب‌سازی: created_at, -created_at, price, -price, measure, -measure, _score"
    )

class ContextNameParams(BaseModel):
    collection_name: Literal["FAQ"]
