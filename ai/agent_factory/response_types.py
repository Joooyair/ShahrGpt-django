"""API / tool response shapes (what we return to the client or the router LLM)."""

from typing import Literal, Optional

from pydantic import BaseModel, Field


class NormalResponse(BaseModel):
    """Plain-text reply when no property cards are attached."""

    explanation: str = Field(
        description="توضیحات کامل جواب کاربر را اینجا برگردان"
    )


class PropertySearchSummary(BaseModel):
    """Compact tool result for the router after search_properties."""

    count: int
    titles: list[str]


class PropertySearchResponseParams(BaseModel):
    """One listing card in the HTTP response."""

    title: str = Field(description="عنوان ملک")
    image_url: str = Field(description="آدرس عکس برای نمایش در فرانت")
    price: Optional[str] = Field(None, description="قیمت ملک برای خرید")
    mortgage: Optional[str] = Field(None, description="قیمت رهن")
    rent: Optional[str] = Field(None, description="قیمت اجاره")
    measure: Optional[float] = Field(description="متراژ ملک")
    rooms: Optional[int] = Field(description="تعداد اتاق خواب ها")
    floor: Optional[str] = Field(
        None,
        description="طبقه ملک؛ مثلاً «۳ از ۴» یا «همکف»",
    )
    location: Optional[str] = Field(
        None,
        description="محلی که ملک در آن واقع شده",
    )
    facilities: Optional[str] = Field(
        None,
        description="امکانات اضافی ملک مثل پارکینگ و انباری و آسانسور و غیره",
    )
    agent: Optional[str] = Field(description="نماینده و مشاور ملک مربوطه")
    agent_phonenumber: Optional[str] = Field(
        description="شماره تماس نماینده و مشاور ملک مربوطه"
    )
    summary: Optional[str] = Field(
        description="خلاصه کوتاه درباره ویژگی های ملک"
    )
    property_url: str = Field(description="url ملک مربوطه")


class PropertySearchFinalResponse(BaseModel):
    """OpenAPI success shape when search returned listings."""

    properties: list[PropertySearchResponseParams]
    explanation: Optional[str] = Field(
        default=None,
        description=(
            "سوالاتی که از کاربر میتوان درباره ویژگی های ملک های موردنظر "
            "پرسید تا سرچ دقیقتری انجام داد"
        ),
    )


class RetrievedContext(BaseModel):
    """Tool result for retrieve_context (FAQ snippets)."""

    contexts: list[str]
    done: bool = True


class ContextNameParams(BaseModel):
    collection_name: Literal["FAQ"]
