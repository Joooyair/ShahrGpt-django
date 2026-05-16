from pydantic import BaseModel, Field
from typing import Optional
import requests
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from openai import OpenAI
from pydantic_ai.providers.openai import OpenAIProvider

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

provider = OpenAIProvider(
    base_url="https://api.gapgpt.app/v1",
    api_key="sk-TVrjGdSDdGgcOoTyOnF3PpoMlxIuf4hVOCZuAvQH4vUroQGS",
)

model = OpenAIChatModel(
    "gpt-5-nano",
    provider=provider
)

agent = Agent(
    model,
    tools=[search_properties]
)

result = agent.run_sync(
    "با همین اطلاعاتی ک بهت دادم سرپ کن و سوال نپرس. آپارتمان دو خوابه زیر ۵ میلیارد با پارکینگ میخوام",
)
print(result.output)


# import json
# results = requests.get('http://api.goooya.ir/api/properties/options/cities',verify = False).json()
# with open('embedding/cities.json', 'w', encoding='utf-8') as file:
#     json.dump(results, file, ensure_ascii=False)

# results = requests.get('/api/properties/options/locations').json()

# resp = requests.post('http://localhost:11434/v1/chat/completions')
# print(resp.content)