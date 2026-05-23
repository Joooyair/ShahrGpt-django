import requests
from pydantic import BaseModel, Field
from typing import Optional
from RAG import rag_utils
from config import gooya_base_url, gooya_api_base_url

class PropertySearchResponseParams(BaseModel):
    price: Optional[str] = Field(
        None,
        description="به صورت 'قیمت:' برگردان"
    )

    measure: Optional[float] = Field(
        description= "به صورت 'متراژ ملک' برگردان"
    )


    rooms: Optional[int] = Field(
        description=  "تعداد اتاق خواب ها"
    )

    floor:  Optional[int] = Field(
        None,
        description= "مشخص میکند ملک طبقه چندم ساختمان است"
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

class PropertySearchRequestParams(BaseModel):

    q: Optional[str] = Field(
        None,
        description="عبارت جستجوی متنی برای جستجو در عنوان، آدرس یا توضیحات ملک"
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
        20,
        description="تعداد نتایج در هر صفحه (حداکثر 100)"
    )

    sort_by: Optional[str] = Field(
        "-created_at",
        description="نحوه مرتب‌سازی نتایج: created_at, -created_at, price, -price, measure, -measure, _score"
    )

def search_properties(request_params: PropertySearchRequestParams) -> dict:
    """
    Primary tool for property inquiries. Use this whenever the user expresses 
    any interest in finding, viewing, or searching for specific real estate listings, 
    apartments, or houses. This is the main tool for your task.
    """
    searching_url = gooya_base_url + 'api/search/properties/'

    # Remove None values
    query_params = request_params.model_dump(exclude_none=True)
    response = requests.get(searching_url, params=query_params, verify=False)
    response.raise_for_status()
    results = response.json()['results']
    for result in results:
        result['url'] = gooya_api_base_url+ f"properties/{result['slug']}"
    return results

def retrieve_context(userInput: str) -> str:
    """
    Secondary tool. ONLY use this if the user asks a general question about 
    the rules, laws, or company information that is NOT related to 
    finding a specific property. Do not use this to search for listings.
    """
    result = rag_utils.fetch_related_context(userInput)
    return str(result)
