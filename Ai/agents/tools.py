from pydantic import BaseModel, Field
from typing import Optional
import requests
from RAG import rag_utils

class PropertySearchParams(BaseModel):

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
        description="شناسه (ID) منطقه یا محله در شهر"
    )

    property_type: Optional[int] = Field(
        None,
        description="شناسه (ID) نوع ملک مثل آپارتمان، ویلا، زمین و غیره"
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

def search_properties(params: PropertySearchParams) -> dict:
    """Search properties using the property search API based on user criteria."""
    url = "http://api.goooya.ir/api/search/properties/"

    # Remove None values
    query_params = params.model_dump(exclude_none=True)
    response = requests.get(url, params=query_params, verify=False)
    response.raise_for_status()
    results = response.json()['results']
    for result in results:
        result['url'] = f"http://api.goooya.ir/api/properties/{result['slug']}"
    return results

def retrieve_context(userInput: str) -> str:
    """Search the knowledge base and return relevant context."""
    result = rag_utils.fetch_related_context(userInput)
    return str(result)
