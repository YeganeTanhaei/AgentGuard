from pathlib import Path
import shutil
import sys

app = Path('dashboard/app.py')
page = Path('dashboard/verified_tool_calls_page.py')
if not app.is_file():
    raise SystemExit('ERROR: dashboard/app.py پیدا نشد. این فایل را از ریشه پروژه اجرا کن.')
if not page.is_file():
    raise SystemExit('ERROR: dashboard/verified_tool_calls_page.py پیدا نشد. ابتدا فایل صفحه را داخل پوشه dashboard قرار بده.')

s = app.read_text(encoding='utf-8')

# Avoid applying the integration twice.
if 'from dashboard import verified_tool_calls_page' in s or 'elif page == "Verified Tool Calls":' in s or '"Verified Tool Calls",' in s:
    raise SystemExit('STOP: به نظر می‌رسد صفحه قبلاً به app.py اضافه شده؛ هیچ تغییری اعمال نشد.')

import_marker = 'from dashboard.services import data_reader as d\n'
menu_marker = '              "Experiments",\n              "Reports",'
reports_marker = '# ----------------------------- REPORTS -----------------------------'

if s.count(import_marker) != 1:
    raise SystemExit('ERROR: محل import دقیقاً یک‌بار پیدا نشد؛ app.py بدون تغییر ماند.')
if s.count(menu_marker) != 1:
    raise SystemExit('ERROR: محل گزینه‌های منو دقیقاً پیدا نشد؛ app.py بدون تغییر ماند.')
if s.count(reports_marker) != 1:
    raise SystemExit('ERROR: محل بخش Reports دقیقاً پیدا نشد؛ app.py بدون تغییر ماند.')

backup = Path('dashboard/app.py.before_vtc_integration')
if backup.exists():
    raise SystemExit(f'STOP: فایل پشتیبان از قبل وجود دارد: {backup}؛ برای جلوگیری از بازنویسی، تغییری اعمال نشد.')
shutil.copy2(app, backup)

s = s.replace(import_marker, import_marker + 'from dashboard import verified_tool_calls_page\n', 1)
s = s.replace(menu_marker, '              "Experiments",\n              "Verified Tool Calls",\n              "Reports",', 1)
branch = 'elif page == "Verified Tool Calls":\n    verified_tool_calls_page.render(st, pd, px, ROOT)\n\n'
s = s.replace(reports_marker, branch + reports_marker, 1)

app.write_text(s, encoding='utf-8')
try:
    compile(s, str(app), 'exec')
    compile(page.read_text(encoding='utf-8'), str(page), 'exec')
except Exception:
    shutil.copy2(backup, app)
    raise

print('SUCCESS: صفحه Verified Tool Calls به منوی داشبورد و app.py متصل شد.')
print('صفحه Experiments دست‌نخورده باقی ماند.')
print(f'پشتیبان app.py: {backup}')
print('بررسی نگارشی هر دو فایل: OK')
