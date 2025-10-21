مشروع ZK Manager عبارة عن خدمة Python تعمل تلقائيًا لجمع سجلات الحضور والانصراف من أجهزة ZKTeco عبر TCP أو UDP (المنفذ 4370)، ثم تخزينها في قاعدة بيانات MySQL وإرسالها (اختياريًا) إلى API خارجي. مناسب للشركات والمنشآت التي ترغب في ربط أجهزة البصمة بنظام ERP أو نظام موارد بشرية بشكل مباشر وسلس. ZK Manager is a lightweight Python service that monitors and synchronizes attendance logs from ZKTeco biometric devices. It connects directly to devices over TCP/UDP (port 4370), stores the records in MySQL, and can optionally push them to a remote API endpoint. Designed for small and medium organizations that need local or hybrid attendance integration.

ZK Manager — مُراقِب أجهزة الحضور (ZKTeco)
خدمة بايثون بسيطة لقراءة سجلات الحضور من أجهزة ZKTeco وحفظها في MySQL (وأيضًا رفعها إلى API).
المشروع يُشغَّل داخل بيئة افتراضية (.venv) ويمكن تشغيله كخدمة أو عبر VS Code.

المزايا
فحص صحة الأجهزة (TCP / ICMP).
جلب سجلات الحضور مع debounce لتفادي الازدواج.
حفظ دفعات إلى جدول attendances.
رفع سجلات إلى API (اختياري).
إعدادات قابلة للتعديل عبر متغيرات بيئة.
محتويات المشروع
zk_manager/manager.py — السكربت الرئيسي (runner).
test_zk.py / probe_zk.py — أدوات اختبار سريعة.
install_requirements.sh — سكربت تثبيت الاعتماديات.
requirements.txt — قائمة باقات pip.
install_service.sh — (اختياري) مثال لتشغيله كخدمة systemd (Linux).
.env.example — مثال متغيرات بيئة.
متطلبات
Python 3.11+ (3.13 تعمل لكن تأكد من توافق الحزم)
MySQL server
وصول للشبكة على الـ IPs الخاصة بأجهزة ZK
صلاحيات لتهيئة virtualenv وpip
تثبيت سريع (على جهاز جديد)
# 1. انسخ المستودع
git clone <YOUR_REPO_URL>
cd <repo-name>

# 2. شغّل السكربت التجهيزي
chmod +x install_requirements.sh
./install_requirements.sh

# 3. فعّل البيئة
source .venv/bin/activate

# 4. عدّل ملف .env أو صدّر المتغيرات المطلوبة
cp .env.example .env
# ثم عدّل .env بحسب بيئتك (DB, API, ...)

# 5. شغّل الخدمة يدوياً
python -m zk_manager.manager
