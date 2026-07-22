# لایه هوش مصنوعی (ShahrGPT)

دستیار گفتگوی املاک گویا. این پوشه «مغز» سیستم است؛ اپ Django مربوط به `Web/agent` فقط پوستهٔ HTTP است.

نسخه انگلیسی: [`README.md`](./README.md)

اگر تازه‌واردید از اینجا شروع کنید: **[چرخه درخواست](#چرخه-درخواست)** → **[سه مسیر پاسخ](#سه-مسیر-پاسخ)** → **[فایل‌های کلیدی](#فایلهای-کلیدی)**.

---

## چرخه درخواست

هر پیام کاربر به **یک** پاسخ JSON تبدیل می‌شود. تا پایان کامل پایپ‌لاین چیزی به کلاینت استریم نمی‌شود.

```text
Client POST { user_input, history? }
        │
        ▼
Web/agent/api/views.py          پارس JSON و محدودیت زمان (timeout)
        │
        ▼
agent_service.get_agent_response
        │
        ├─ ساخت تاریخچه پیام (چند نوبت آخر)
        ├─ باز کردن کلاینت httpx مشترک
        └─ AgentDeps (کیسه خالی عوارض جانبی)
                │
                ▼
        ┌───────────────────────────────────────┐
        │  Router LLM (pydantic-ai)             │
        │  model = AGENT_MODEL                  │
        │  tools = search_properties |          │
        │          retrieve_context             │
        │  حداکثر یک ابزار در هر درخواست        │
        └───────────────────────────────────────┘
                │
                │  ابزار اجرا می‌شود → روی AgentDeps می‌نویسد
                ▼
        سرویس بعد از هر گام گراف، deps را چک می‌کند
                │
        ┌───────┼───────────────────────────────┐
        │       │                               │
        ▼       ▼                               ▼
   جستجو پر   FAQ پر شده                    بدون ابزار
   شده                                        اجرا نشده
        │       │                               │
        ▼       ▼                               ▼
   قالب فارسی  write_faq_reply              متن خودِ روتر
   ثابت        (LIGHT_REPLY_MODEL)          NormalResponse
        │       │                               │
        └───────┴───────────────────────────────┘
                        │
                        ▼
              build_agent_payload → JSON
```

### مرحله‌به‌مرحله

| مرحله | کجا | چه اتفاقی می‌افتد |
|------|--------|----------------|
| 1 | `views.GetAgentResponseView` | خواندن `user_input` و در صورت وجود `history`. اعمال timeout. |
| 2 | `history.build_message_history` | تبدیل نوبت‌های قبلی به پیام‌های pydantic-ai. |
| 3 | `get_agent_response` | ساخت `AgentDeps` و اجرای `_run_router_then_reply`. |
| 4 | روتر (`factory.create_agent`) | مدل پرامپت‌ها و ابزارها را می‌خواند. جستجو، FAQ، یا متن ساده را انتخاب می‌کند. |
| 5 | ابزار (اگر باشد) | داده را می‌گیرد و **روی `AgentDeps` ذخیره می‌کند**. جمله نهایی کاربر را نمی‌سازد. |
| 6 | خروج زودهنگام | سرویس `search_was_called` یا `faq_contexts` را می‌بیند و **گراف ایجنت را متوقف** می‌کند. |
| 7 | سازنده پاسخ | قالب (جستجو)، LLM دوم (FAQ)، یا متن روتر (بدون ابزار). |
| 8 | `build_agent_payload` | در صورت جستجو، کارت‌های ملک را ضمیمه می‌کند و JSON برمی‌گرداند. |

**نکته مهم:** بعد از اجرای ابزار، به روتر برای نوشتن پاسخ بلند کاربر اعتماد نمی‌کنیم. این عمدی است (سریع‌تر و یکنواخت‌تر). پرامپت به مدل می‌گوید: ابزار درست را انتخاب کن و پارامترها را دقیق پر کن.

---

## سه مسیر پاسخ

### الف) جستجوی ملک

1. روتر `search_properties` را با `PropertySearchRequestParams` صدا می‌زند.
2. ابزار به API گویا (`api/search/properties/`) می‌زند و نتایج را به کارت ملک نگاشت می‌کند.
3. `deps.search_was_called = True` و `deps.properties = [...]` را ست می‌کند.
4. سرویس یک **قالب فارسی ثابت** برمی‌گرداند (بدون LLM دوم).
5. بدنه پاسخ:

```json
{
  "properties": [ { "title", "image_url", "price", ... } ],
  "explanation": "N ملک پیدا شد. ..."
}
```

### ب) FAQ / دانش شرکت

1. روتر `retrieve_context` را صدا می‌زند.
2. ابزار سؤال را embed می‌کند → جستجو در Qdrant FAQ → بلوک‌های سؤال/جواب را روی `deps.faq_contexts` می‌گذارد.
3. سرویس `light_reply.write_faq_reply` را صدا می‌زند (مدل ارزان، بدون ابزار).
4. اگر LLM خطا بدهد، به خط `A:` اولین اسنیپت برمی‌گردد.
5. بدنه پاسخ:

```json
{
  "explanation": "..."
}
```

### ج) بدون ابزار (سلام، رد درخواست خارج از حوزه، و غیره)

1. روتر با `NormalResponse(explanation=...)` تمام می‌شود.
2. سرویس همان متن را بدون تغییر برمی‌گرداند.

---

## چرا `AgentDeps` وجود دارد؟

`AgentDeps` وضعیت اشتراکیِ **هر درخواست** بین ابزارها و سرویس است:

| فیلد | توسط چه کسی ست می‌شود | معنی |
|--------|--------|---------|
| `http_client` | سرویس | کلاینت HTTP ناهم‌زمان مشترک |
| `search_was_called` | `search_properties` | مسیر جستجو؛ توقف روتر |
| `properties` | `search_properties` | کارت‌های ملک برای API |
| `faq_contexts` | `retrieve_context` | اسنیپت‌های Q/A برای LLM پاسخ FAQ |

سرویس بعد از هر گام گراف pydantic-ai این فلگ‌ها را چک می‌کند. همین early-exit مهم‌ترین بخش «هوشمند» کد است که جونیور باید اول یاد بگیرد — ببینید `_run_router_then_reply` در `Web/agent/services/agent_service.py`.

---

## پوشه‌ها

```text
ai/
  README.md                 نسخه انگلیسی
  README.fa.md              ← شما اینجا هستید
  config.py                 مدل‌ها، URLها، فلگ لاگ
  http_client.py            کلاینت httpx ناهم‌زمان مشترک
  agent_factory/
    factory.py              ساخت Agent روتر
    systemPrompt.txt        دستورالعمل مسیریابی ابزار
    business_context.txt    چارچوب کوتاه کسب‌وکار
    tools.py                search_properties، retrieve_context
    deps.py                 AgentDeps
    light_reply.py          LLM پاس دوم مخصوص FAQ
    search_params.py        اسکیمای فیلتر گویا (پر‌شده توسط LLM)
    response_types.py       NormalResponse، کارت ملک، …
    param_types.py          re-export (سازگاری عقب‌رو)
    agent_logging.py        زمان‌بندی گام‌ها وقتی AGENT_LOGGING=true
  embedding/                متن → بردار
  RAG/                      جستجوی Qdrant + امتیاز واژگانی (لاگ)
  melk_agent_script.py      اسکریپت تست دستی (مسیر پروداکشن نیست)
```

سمت Django (زیر `ai/` نیست، ولی بخشی از چرخه است):

```text
Web/agent/
  api/views.py              HTTP POST
  services/agent_service.py هماهنگی + سازنده‌های پاسخ
  services/history.py       پارس تاریخچه / پیام‌های pydantic-ai
```

---

## فایل‌های کلیدی

| فایل | نقش |
|------|------|
| `Web/agent/services/agent_service.py` | **هماهنگ‌کننده** — اول این را بخوانید |
| `ai/agent_factory/factory.py` | ساخت ایجنت روتر |
| `ai/agent_factory/tools.py` | ابزارها: جستجوی گویا + FAQ RAG |
| `ai/agent_factory/deps.py` | کیسه عوارض جانبی |
| `ai/agent_factory/light_reply.py` | LLM دوم فقط برای FAQ |
| `ai/agent_factory/systemPrompt.txt` | روتر اجازه چه کاری دارد |
| `ai/config.py` | `AGENT_MODEL`، `LIGHT_REPLY_MODEL`، URLها |

---

## تنظیمات / متغیرهای محیطی

| نام | کاربرد |
|------|---------|
| `GAP_GPT_API_KEY` | کلید API مدل (GapGPT سازگار با OpenAI) |
| `AGENT_MODEL` | مدل روتر / انتخاب ابزار (پیش‌فرض `gpt-4o-mini`) |
| `LIGHT_REPLY_MODEL` | مدل پاسخ FAQ (پیش‌فرض `gpt-4o-mini`) |
| `EMBEDDING_URL` | سرویس embedding برای FAQ |
| `QDRANT_URL` | دیتابیس برداری FAQ |
| `AGENT_LOGGING` | `true` → زمان‌بندی گام‌ها در کنسول + فایل لاگ |
| `AGENT_LOG_FILE` | مسیر سفارشی لاگ (پیش‌فرض `logs/agent.log`) |

---

## دیباگ پاسخ کند یا غلط

1. `AGENT_LOGGING=true` بگذارید و یک درخواست بزنید.
2. در لاگ، خلاصه زمان‌بندی را ببینید:
   - `llm_model_request` → انتظار روتر
   - `call_tools[search_properties]` / `retrieve_context` → ابزار / شبکه / embed
   - `faq_reply_llm` / `search_reply_template` → سازنده متن نهایی
3. مطمئن شوید کدام مسیر اجرا شده (`property search` یا `FAQ light reply` یا `text only` در پایان ران).

---

## مدل ذهنی (یک جمله)

**روتر ابزار را انتخاب و پارامترها را پر می‌کند؛ ابزارها داده را می‌گیرند و روی `AgentDeps` می‌گذارند؛ سرویس روتر را متوقف می‌کند و جمله نهایی را می‌سازد.**
