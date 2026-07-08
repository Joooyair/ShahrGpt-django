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

    min_year_built: Optional[int] = Field(
        None,
        description="حداقل سال ساخت ملک"
    )

    max_year_built: Optional[int] = Field(
        None,
        description="حداکثر سال ساخت ملک"
    )

    has_parking: Optional[bool] = None

    has_storage: Optional[bool] = None

    has_elevator: Optional[bool] = None

    has_balcony: Optional[bool] = None

    has_pool: Optional[bool] = None

    has_security: Optional[bool] = Field(
        None,
        description="اگر ساختمان نگهبانی یا سیستم امنیتی داشته باشد مقدار true"
    )

    urgent: Optional[bool] = Field(
        None,
        description="اگر آگهی فوری باشد مقدار true"
    )

    under_price: Optional[bool] = Field(
        None,
        description="اگر ملک زیر قیمت بازار باشد مقدار true"
    )

    exchange: Optional[bool] = Field(
        None,
        description="اگر ملک قابل معاوضه باشد مقدار true"
    )

    page: Optional[int] = Field(
        1,
        description="شماره صفحه نتایج"
    )

    page_size: Optional[int] = Field(
        5,
        description="تعداد نتایج در هر صفحه (حداکثر 10)"
    )

    sort_by: Optional[str] = Field(
        "-created_at",
        description="نحوه مرتب‌سازی نتایج: created_at, -created_at, price, -price, measure, -measure, _score"
    )

class ContextNameParams(BaseModel):
    collection_name: Literal["FAQ"]
