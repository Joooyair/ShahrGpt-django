# لایه هوش مصنوعی (ShahrGPT)

دستیار گفتگوی املاک گویا. این پوشه «مغز» سیستم است؛ اپ Django مربوط به `Web/agent` فقط پوستهٔ HTTP است.

نسخه انگلیسی: [`README.md`](./README.md)

اگر تازه‌واردید از اینجا شروع کنید: **[به زبان ساده](#به-زبان-ساده)** → **[یک درخواست را امتحان کنید](#یک-درخواست-را-امتحان-کنید)** → **[چرخه درخواست](#چرخه-درخواست)** → **[سه مسیر پاسخ](#سه-مسیر-پاسخ)** → **[فایل‌های کلیدی](#فایلهای-کلیدی)**.

---

## به زبان ساده

این اصطلاح‌ها زیاد در این پوشه می‌آیند. اول معنی ساده:

| اصطلاح | معنی ساده |
|------|----------------|
| **روتر (Router)** | اولین تماس با LLM. فقط انتخاب می‌کند: جستجوی ملک، گرفتن FAQ، یا پاسخ کوتاه بدون ابزار. |
| **ابزار (Tool)** | یک تابع پایتون که روتر می‌تواند صدا بزند (`search_properties` یا `retrieve_context`). |
| **AgentDeps** | یک آبجکت کوچک برای *همین یک درخواست*. ابزارها نتیجه را اینجا می‌گذارند؛ سرویس می‌خواند. دیتابیس نیست. |
| **گام گراف / گام روتر** | یک تیک از حلقه ایجنت (از مدل بپرس → شاید ابزار اجرا شود → دوباره بپرس). اغلب بعد از ابزار زود متوقف می‌شویم. |
| **Light reply / پاس دوم** | یک تماس جداگانه LLM **بدون ابزار**. فقط جمله نهایی فارسی را از نتایج ابزار می‌نویسد. |
| **خروج زودهنگام (Early exit)** | وقتی ابزار `AgentDeps` را پر کرد، روتر را متوقف می‌کنیم و خودمان پاسخ کاربر را می‌سازیم. |

---

## یک درخواست را امتحان کنید

اندپوینت: `POST /agent/response/` با بدنه `{"user_input": "..."}` (اختیاری: `history`).  
با `AGENT_LOGGING=true`، خط لاگ `final response type: …` می‌گوید کدام مسیر اجرا شده.

### ۱) FAQ — `گویا چیه`

| | |
|--|--|
| **مسیر** | FAQ |
| **لاگ** | `FAQ light reply` + `faq_reply_llm … model=gpt-4o` |
| **چه می‌شود** | روتر `retrieve_context` را صدا می‌زند → اسنیپت FAQ از Qdrant → LLM دوم جواب را می‌نویسد |
| **این فایل‌ها را باز کنید** | ۱. `Web/agent/services/agent_service.py` (`_run_router_then_reply`، `_faq_explanation`) · ۲. `ai/agent_factory/tools.py` (`retrieve_context`) · ۳. `ai/agent_factory/light_reply.py` (`write_faq_reply`) · ۴. `ai/config.py` (`FAQ_REPLY_MODEL`) |

### ۲) جستجوی ملک — `آپارتمان اجاره‌ای در دماوند`

| | |
|--|--|
| **مسیر** | جستجو |
| **لاگ** | `property search` + `search_reply_llm … model=gpt-4o-mini` |
| **چه می‌شود** | روتر `search_properties` را صدا می‌زند → لیستینگ از API گویا → LLM دوم توضیح کوتاه کنار کارت‌ها می‌نویسد |
| **این فایل‌ها را باز کنید** | ۱. `agent_service.py` (`_search_explanation`) · ۲. `tools.py` (`search_properties`) · ۳. `light_reply.py` (`write_search_reply`) · ۴. `ai/agent_factory/search_params.py` (فیلترهایی که روتر پر می‌کند) |

### ۳) بدون ابزار — `سلام`

| | |
|--|--|
| **مسیر** | فقط متن |
| **لاگ** | `text only` (بدون `call_tools[…]`) |
| **چه می‌شود** | روتر مستقیم جواب می‌دهد؛ نه جستجو، نه FAQ، نه LLM دوم |
| **این فایل‌ها را باز کنید** | ۱. `agent_service.py` (انتهای `_run_router_then_reply`، شاخه بدون ابزار) · ۲. `ai/agent_factory/system_prompts/router_system.txt` |

بعد از یک نوبت موفق، `logs/agent.log` و یک خط از `logs/agent_usage.jsonl` را ببینید (`path`، `calls[].model`).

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
        └─ AgentDeps (کیسه خالی برای نتایج ابزارِ همین درخواست)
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
        سرویس بعد از هر گام روتر، deps را چک می‌کند
                │
        ┌───────┼───────────────────────────────┐
        │       │                               │
        ▼       ▼                               ▼
   جستجو پر   FAQ پر شده                    بدون ابزار
   شده                                        اجرا نشده
        │       │                               │
        ▼       ▼                               ▼
   write_search_reply   write_faq_reply              متن خودِ روتر
   (SEARCH_REPLY_MODEL)  (FAQ_REPLY_MODEL)            NormalResponse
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
| 6 | خروج زودهنگام | سرویس `search_was_called` یا `faq_contexts` را می‌بیند و **حلقه ایجنت را متوقف** می‌کند. |
| 7 | سازنده پاسخ (light reply) | LLM دوم جمله نهایی را از عناوین جستجو / اسنیپت FAQ می‌نویسد، یا از متن خودِ روتر استفاده می‌کنیم وقتی ابزاری نبود. |
| 8 | `build_agent_payload` | در صورت جستجو، کارت‌های ملک را ضمیمه می‌کند و JSON برمی‌گرداند. |

**نکته مهم:** بعد از اجرای ابزار، به روتر برای نوشتن پاسخ بلند کاربر اعتماد نمی‌کنیم. این عمدی است (سریع‌تر و یکنواخت‌تر). پرامپت به مدل می‌گوید: ابزار درست را انتخاب کن و پارامترها را دقیق پر کن.

---

## سه مسیر پاسخ

### الف) جستجوی ملک

1. روتر `search_properties` را با `PropertySearchRequestParams` صدا می‌زند.
2. ابزار به API گویا (`api/search/properties/`) می‌زند و نتایج را به کارت ملک نگاشت می‌کند.
3. `deps.search_was_called = True` و `deps.properties = [...]` را ست می‌کند.
4. سرویس `light_reply.write_search_reply` را صدا می‌زند (مدل ارزان؛ عناوین + پیام کاربر + تاریخچه).
5. اگر LLM خطا بدهد، به یک قالب کوتاه فارسی برمی‌گردد.
6. بدنه پاسخ:

```json
{
  "properties": [ { "title", "image_url", "price", ... } ],
  "explanation": "..."
}
```

### ب) FAQ / دانش شرکت

1. روتر `retrieve_context` را صدا می‌زند.
2. ابزار سؤال را embed می‌کند → جستجو در Qdrant FAQ → بلوک‌های سؤال/جواب را روی `deps.faq_contexts` می‌گذارد.
3. سرویس `light_reply.write_faq_reply` را صدا می‌زند (`FAQ_REPLY_MODEL`، بدون ابزار).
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

`AgentDeps` وضعیت اشتراکیِ **یک درخواست HTTP** است: ابزارها نتیجه را داخلش می‌نویسند؛ سرویس می‌خواند و تصمیم می‌گیرد بعدی چه باشد.

| فیلد | توسط چه کسی ست می‌شود | معنی |
|--------|--------|---------|
| `http_client` | سرویس | کلاینت HTTP ناهم‌زمان مشترک |
| `search_was_called` | `search_properties` | مسیر جستجو؛ توقف روتر |
| `properties` | `search_properties` | کارت‌های ملک برای API |
| `faq_contexts` | `retrieve_context` | اسنیپت‌های Q/A برای LLM پاسخ FAQ |

بعد از هر گام روتر، سرویس این فلگ‌ها را چک می‌کند. اگر ابزار آن‌ها را پر کرده باشد، **خروج زودهنگام** می‌کنیم (حلقه را قطع) و helper مربوط به light reply را صدا می‌زنیم. همین الگو مهم‌ترین بخش «هوشمند» کد است که جونیور باید اول یاد بگیرد — ببینید `_run_router_then_reply` در `Web/agent/services/agent_service.py`.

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
    system_prompts/
      router_system.txt     دستورالعمل مسیریابی ابزار
      business_context.txt  چارچوب کوتاه کسب‌وکار
      faq_reply_system.txt  دستورالعمل پاس دوم FAQ
      search_reply_system.txt  دستورالعمل پاس دوم جستجو
    tools.py                search_properties، retrieve_context
    deps.py                 AgentDeps
    light_reply.py          LLM پاس دوم برای FAQ و جستجو
    usage_logging.py        لاگ JSONL توکن / هزینه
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
| `ai/agent_factory/deps.py` | کیسهٔ هر درخواست برای نتایج ابزار (`AgentDeps`) |
| `ai/agent_factory/light_reply.py` | LLM پاس دوم: جمله نهایی FAQ و جستجو |
| `ai/agent_factory/usage_logging.py` | لاگر JSONL توکن / هزینه |
| `ai/agent_factory/system_prompts/` | پرامپت‌های سیستم روتر / FAQ / جستجو + زمینه کسب‌وکار |
| `ai/config.py` | `AGENT_MODEL`، `SEARCH_REPLY_MODEL`، `FAQ_REPLY_MODEL`، URLها |

---

## تنظیمات / متغیرهای محیطی

| نام | کاربرد |
|------|---------|
| `AGENT_API_KEY` | کلید API مدل (ارائه‌دهندگان سازگار با OpenAI) |
| `AGENT_MODEL` | مدل روتر / انتخاب ابزار (پیش‌فرض `gpt-4o-mini`) |
| `SEARCH_REPLY_MODEL` | مدل پاسخ جستجوی ملک (پیش‌فرض `gpt-4o-mini`) |
| `FAQ_REPLY_MODEL` | مدل پاسخ FAQ (پیش‌فرض `gpt-4o`) |
| `EMBEDDING_URL` | سرویس embedding برای FAQ |
| `QDRANT_URL` | دیتابیس برداری FAQ |
| `AGENT_LOGGING` | `true` → زمان‌بندی گام‌ها در کنسول + فایل لاگ |
| `AGENT_LOG_FILE` | مسیر سفارشی لاگ (پیش‌فرض `logs/agent.log`) |
| `AGENT_USAGE_LOGGING` | JSONL توکن/هزینه (پیش‌فرض `true`) |
| `AGENT_USAGE_LOG_FILE` | مسیر سفارشی (پیش‌فرض `logs/agent_usage.jsonl`) |
| `AGENT_USAGE_SUMMARY_FILE` | شمارنده‌های پایدار JSON (پیش‌فرض `logs/agent_usage_summary.json`) |
| `LLM_INPUT_USD_PER_1M` | تخمین $/۱M توکن ورودی (پیش‌فرض `0.15`) |
| `LLM_OUTPUT_USD_PER_1M` | تخمین $/۱M توکن خروجی (پیش‌فرض `0.60`) |
| `LLM_CACHED_INPUT_USD_PER_1M` | تخمین $/۱M ورودی کش‌شده (پیش‌فرض `0.075`) |

Docker Compose پوشه `./logs` را به کانتینر mount می‌کند تا فایل‌ها بعد از rebuild باقی بمانند.

---

## لاگ توکن / هزینه

هر نوبت موفق ایجنت یک خط JSON به `logs/agent_usage.jsonl` اضافه می‌کند (روتر + در صورت وجود پاس دوم / light-reply، USD تخمینی، شمارنده‌های process از شروع worker). هزینه‌ها **تخمینی** هستند؛ نرخ‌ها را با قیمت GapGPT هم‌تراز کنید.

همچنین `logs/agent_usage_summary.json` را با شمارنده‌های پایدار به‌روز می‌کند — در پروداکشن همین فایل را باز کنید:

```json
{
  "success_count": 42,
  "by_path": { "search": 20, "faq": 10, "text": 12 },
  "total_usd": 0.0123,
  "requests_per_usd": 3414.63,
  "updated_at": "…"
}
```

جمع روی کل JSONL (اختیاری):

```bash
python -c "import json; p='logs/agent_usage.jsonl'; rows=[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]; n=len(rows); u=sum(r['totals']['usd'] for r in rows); print(f'{n} requests, ${u:.6f} total, {n/u:.1f} req per $1' if u else f'{n} requests, $0')"
```

---

## دیباگ پاسخ کند یا غلط

1. `AGENT_LOGGING=true` بگذارید و یک درخواست بزنید.
2. در لاگ، خلاصه زمان‌بندی را ببینید:
   - `llm_model_request` → انتظار روتر
   - `call_tools[search_properties]` / `retrieve_context` → ابزار / شبکه / embed
   - `faq_reply_llm` / `search_reply_llm` → سازنده متن نهایی
3. مطمئن شوید کدام مسیر اجرا شده (`property search` یا `FAQ light reply` یا `text only` در پایان ران).
4. برای توکن / هزینه همان نوبت، `logs/agent_usage.jsonl` را ببینید (و `calls[].model` برای مدل هر تماس).

---

## مدل ذهنی (یک جمله)

**روتر ابزار را انتخاب و پارامترها را پر می‌کند؛ ابزارها داده را می‌گیرند و روی `AgentDeps` می‌گذارند؛ سرویس روتر را متوقف می‌کند و LLM دوم (یا متن کوتاه خودِ روتر) جمله نهایی را می‌نویسد.**
