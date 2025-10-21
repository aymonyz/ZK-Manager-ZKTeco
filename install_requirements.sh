#!/usr/bin/env bash
# =========================================================
# تثبيت كل المكتبات المطلوبة لمشروع ZK Manager + NewErp
# =========================================================
set -e

echo "🔧 بدء تثبيت المكتبات..."

# إنشاء بيئة افتراضية إن لم تكن موجودة
if [ ! -d ".venv" ]; then
  echo "🧱 إنشاء بيئة افتراضية..."
  python3 -m venv .venv
fi

# تفعيل البيئة
source .venv/bin/activate

# تحديث أدوات التثبيت
echo "⬆️  تحديث pip و setuptools و wheel..."
pip install --upgrade pip setuptools wheel

# تثبيت المكتبات الأساسية للمشروع
echo "📦 تثبيت المكتبات المطلوبة..."
pip install \
    mysql-connector-python \
    requests \
    pyzk \
    python-dotenv \
    schedule \
    pytz \
    rich \
    loguru

echo "✅ تم تثبيت جميع المكتبات بنجاح!"
