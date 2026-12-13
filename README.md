# AgentGuard — بازیابی آگاه از خطا برای workflowهای چندمرحله‌ای

پروژه درس سیستم‌های توزیع‌شده (سناریوی ۲: بازتولید/ارزیابی تجربی).
پروپوزال: سه رویکرد **A** (retry ساده)، **B** (checkpoint + idempotency)، **C** (AgentGuard) روی سه سرویس
`order → inventory(order_id) → payment(order_id)` با پنج متریک.

## نصب (Mac / Linux / Windows)
```bash
python -m venv .venv
source .venv/bin/activate          # ویندوز: .venv\Scripts\activate
pip install -r requirements.txt
```
نسخه‌های دقیق تست‌شده: `requirements-lock.txt`.

## اجرای آزمایش‌ها (بدون نیاز به سرویس HTTP)

```bash
python -m pytest -q
python -m lab.runner --experiment e1
python -m lab.runner --experiment e2
python -m lab.runner --experiment e3
python -m lab.runner --experiment e5
python -m lab.analyze
```

E4 آزمایش کنترل‌شدهٔ Verification و Reconciliation است.
E5 شامل ۲۸٬۸۰۰ episode برای ارزیابی شدت خطا و robustness است.
آزمایش‌ها را جداگانه اجرا کنید تا نتایج قبلی بازنویسی نشوند.

## دمو با سرویس‌های واقعی + داشبورد
```bash
python -m database.database
python -m uvicorn services.order_service:app --port 8001 &
python -m uvicorn services.inventory_service:app --port 8002 &
python -m uvicorn services.payment_service:app --port 8003 &
python experiments/run_response_loss.py
python experiments/run_crash_recovery.py
python experiments/run_insufficient_stock.py          # compensation
python -m streamlit run dashboard/app.py              # صفحهٔ Experiments نتایج lab را نشان می‌دهد
```
متغیر `AGENTGUARD_DB` مسیر دیتابیس ledger را عوض می‌کند (تست‌ها و lab از آن استفاده می‌کنند).

## معماری
| بخش | فایل |
|---|---|
| پروتکل AgentGuard (ledger، key، verify-before-retry، reconciliation، compensation) | `agentguard/executor.py` |
| ledger پایدار (SQLite) و checkpoint | `agentguard/ledger.py`, `checkpoint.py`, `coordinator.py` |
| انتقال HTTP (دمو) | `agent/http_transport.py`, `agent/workflow.py` |
| شبیه‌ساز: ساعت مجازی، سرویس‌ها، ledger اثرات | `lab/world.py` |
| تزریق خطا در مرز سرویس | `lab/boundary.py` |
| رویکردهای A / A6 / B / C و ablationهای C | `lab/policies.py` |
| grader (فقط از ledger اثرات می‌خواند) | `lab/grader.py` |
| ماتریس آزمایش و تحلیل | `lab/runner.py`, `lab/analyze.py` |

**یک پیاده‌سازی برای C:** دمو (HTTP) و آزمایش (شبیه‌ساز) هر دو `agentguard.executor.run_guarded` را اجرا می‌کنند؛
فقط Transport فرق دارد.

## طراحی آزمایش
**قراردادهای سرویس (contract):**
`native` — فقط payment روی key دوپلیکیت‌زدایی می‌کند؛ order/inventory key را فقط ذخیره می‌کنند (read-back با key ممکن است).
`keys` — هر سه سرویس دوپلیکیت‌زدایی می‌کنند.
`native_noread` — مثل native، ولی order و inventory هیچ read-back ندارند (فقط payment).
`native_stale` — مثل native، ولی read-back برای order/inventory «نهایتاً سازگار» است: اثر فقط بعد از یک تأخیر log-uniform بین ۵ تا ۶۰۰ ثانیه دیده می‌شود (payment قوی). تأخیر n‌امین اجرای هر step فقط به (seed، step، n) وابسته است، پس برای همهٔ policyها یکسان است.

**رویکردها:** `A` (retry ساده، ۴ تلاش، بدون حافظه)، `A6` (A با همان بودجهٔ زمانی B/C)،
`A_sdk` (A با key ثابت per-step مثل sdk-retry)، `B_ref` (رفتار واقعی `reference-agent/` همان‌طور که هست)،
`B` (پایهٔ قوی‌تر: checkpoint + key سمت سرویس + retry هم‌کلید)، `C` (AgentGuard).
واریانت‌های C: `C_retry` (روی read-back ناممکن کورکورانه retry کند)، `C_nowait`، `C_noverify`، `C_nocomp`، `C_norecon`، و `C_d<Δ>` (E3).
بودجهٔ retry برای A6/B/C: ۶۰۰ ثانیهٔ مجازی به ازای هر step (نه تعداد تلاش).

**E1 — ماتریس قطعی:** یک fault روی یک step (۳۳ سلول × ۲۰ instance × ۴ contract × ۱۱ policy). نتیجه تقریباً مستقل از instance است
(فقط `timeout_late_tail` تنوع دارد)، پس **بازهٔ اطمینان گزارش نمی‌شود**؛ فقط سهم (step × instance).
faultها: `timeout_pre/post`، `http500_pre/post`، `timeout_late` (۹۰ ثانیه)، `timeout_late_tail` (log-uniform ۴۰ثانیه تا ۲ساعت)،
`duplicate_delivery`، `outage` (۶۰ ثانیه)، `crash_after_commit`، `crash_between`، `biz_fail`.
جفت‌های `_pre/_post` پاسخ و زمان یکسان دارند (تست دارد).

**E2 — آمیزهٔ تصادفی (برای آمار):** ۵۰۰ instance مستقل به ازای هر (policy، contract). هر درخواست با احتمال ۰٫۲۵ دچار یکی از
۹ نوع خطا می‌شود، ۱۵٪ episodeها یک رد تجاری پایدار دارند، و بین stepها با احتمال ۰٫۰۵ crash رخ می‌دهد؛ تأخیر هر درخواست تصادفی است.
خطای k‌امین درخواست هر step فقط به (instance، step، k) وابسته است، نه به رفتار policy ⇒ **همهٔ policyها همان برنامهٔ خطا را می‌بینند (paired)**.
بازهٔ Wilson و آزمون علامت دقیق فقط روی E2 معنا دارند.

**E3 — جاروب wait-Δ:** C با Δ∈{0,30,60,120,300,900,3600} روی همان بار E2.

## تعریف متریک‌ها (روی `effects`، ground truth)
| متریک | تعریف |
|---|---|
| duplicate rate | سهم episodeهایی که برای حداقل یک step بیش از یک اجرای واقعی ثبت شده (حتی اگر بعداً جبران شود) |
| completion (TS) | هر سه اثر لازم، حداقل یک‌بار فعال‌اند (فقط episodeهای بدون رد تجاری) |
| EOS | TS و بدون هیچ اجرای تکراری |
| consistent final state | abort تمیز، یا TS بدون duplicate زنده (یعنی نه orphan، نه residual duplicate) |
| recovery rate | سهم episodeهای دارای fault که حالت نهایی «درست» است (EOS؛ برای رد تجاری: abort تمیز) |
| escalated | workflow رها شد چون نتیجهٔ یک write قابل‌تشخیص نبود (هیچ جبرانی انجام نمی‌شود) |
| time-to-TS | زمان مجازی از اولین fault تا پایان، **روی زیرمجموعه‌ای که همهٔ policyهای مقایسه‌شده به TS رسیده‌اند** + سهم censored |
| overhead | درخواست‌ها، readها، اتصال‌های ledger (شمارش، نه زمان دیوار) |

## یافته‌هایی دربارهٔ `reference-agent` (agent-durable-execution) برای گزارش
با خواندن `durable_agent/loop.py` و تست تفاضلی (`tests/test_reference_equivalence.py`: ۵۱۶ episode، صفر اختلاف بین `B_ref` و حلقهٔ واقعی):
1. **کلید idempotency هرگز به سرویس نمی‌رسد:** حلقه `tool(step.arguments, token)` را صدا می‌زند و key فقط در رجیستری/لاگ محلی می‌ماند. پس در contract `keys` هم lost-ack دوپلیکیت می‌دهد.
2. **retry داخل حلقه نیست:** step ناموفق ثبت می‌شود و حلقه به step بعدی می‌رود.
3. **resume از «آخرین success + ۱» شروع می‌کند:** اگر step بعدی موفق شده باشد، step ناموفق قبلی هرگز دوباره اجرا نمی‌شود (مثلاً payment انجام می‌شود ولی reservation نه).
4. **plan ایستاست:** آرگومان‌ها هنگام ساخت plan ثابت‌اند، پس وابستگی داده‌ای بین stepها (order_id) را نمی‌توان بیان کرد (در adapter با closure حل شد).
5. tools موجود mock‌اند و پوشه فایل LICENSE ندارد (قبل از انتشار بررسی کنید).
بنابراین `B_ref` ≈ «A + checkpoint-resume با نقص ۳»، و `B` پایهٔ قوی‌تری است که کلید را به سرویس می‌فرستد. مقایسهٔ اصلی را با `B` (محافظه‌کارانه) بنویسید و `B_ref` را برای نشان‌دادن مرجع «همان‌طور که منتشر شده» بیاورید.

1. agent اسکریپتی است، نه LLM؛ اعداد مطلق LIMBO قابل مقایسه نیستند، فقط الگوهای ساختاری.
2. A بدون حافظهٔ پایدار است (بعد از crash از اول)، `A_sdk` هم همین‌طور؛ فقط B و C حافظه دارند.
3. `B_ref` یک emulation است (نه import)، ولی با حلقهٔ واقعی روی ۵۱۶ episode تطبیق داده شده؛ `B` پایهٔ قوی‌تر ماست و در `reference-agent/` وجود ندارد.
4. read-back در `native`/`keys` قوی است؛ `native_stale` تأخیر مستقل از fault را مدل می‌کند (۵ تا ۶۰۰ ثانیه، log-uniform) و `native_noread` نبود endpoint را.
5. سرویس‌های شبیه‌سازی‌شده؛ فقط سه step؛ یک workflow در هر زمان (بدون رقابت/concurrency).
6. وابستگی order→inventory→payment فقط در شبیه‌ساز اعتبارسنجی می‌شود؛ سرویس HTTP فقط `order_id` را ذخیره می‌کند.
7. در `native` پارامتر Δ=۱۲۰ ثانیه ثابت است؛ با تأخیر heavy-tail هیچ Δ ثابتی کامل نیست (E3 این trade-off را نشان می‌دهد).
8. crash در lab یک exception درون‌فرایندی است (ledger واقعی SQLite است)؛ kill واقعی فقط در دموی HTTP است.
9. `reconcile` به‌تنهایی نتیجهٔ نهایی را عوض نمی‌کند (`C_norecon` ≡ `C`)؛ ارزشش ledger درست است، نه اثر نهایی.

## بازتولید مقاله Verified Tool Calls (2026)

این آزمایش بازسازی مستقل پروتکل مقاله Verified Tool Calls Improve LLM Agent Reliability Under Non-Atomic Failures است و از آزمایش‌های اختصاصی AgentGuard یعنی E1 تا E5 جدا نگه داشته می‌شود.

### اجرای کامل
```bash
python verified_tool_calls_reproduction/reproduction/run_reproduction.py
```

### اجرای سریع برای بررسی
```bash
python verified_tool_calls_reproduction/reproduction/run_reproduction.py --episodes 2 --out /tmp/vtc_smoke
```

### خروجی‌ها
نتایج در `results/verified_tool_calls/` ذخیره می‌شوند:
- `main_episodes.csv` و `main_summary.csv`: اجرای اصلی
- `ablation_episodes.csv` و `ablation_summary.csv`: آزمایش Ablation
- `metadata.json`: تنظیمات اجرا

اجرای پیش‌فرض شامل ۳۰۰ episode اصلی و ۷۵ episode مربوط به Ablation است.

**محدودیت:** این کد بازسازی مستقل پروتکل است، نه پیاده‌سازی رسمی نویسندگان. Gemini Flash-Lite و LangGraph در آن اجرا نمی‌شوند و برخی رفتارهای خطا، از جمله partial success، بر اساس فرض‌های شبیه‌سازی مدل شده‌اند؛ بنابراین نباید آن را تکرار دقیق اعداد مقاله دانست.

مرجع: https://arxiv.org/abs/2608.02645
