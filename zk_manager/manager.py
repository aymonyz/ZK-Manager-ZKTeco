# -*- coding: utf-8 -*-
# zk_manager/manager.py

import os
import json
import time
import logging
import datetime as dt
from threading import Thread, Event
from collections import defaultdict
from datetime import timedelta
from logging.handlers import RotatingFileHandler

import mysql.connector
import requests
from zk import ZK
from zk.exception import ZKError

# =============================
# إعدادات عامة من البيئة
# =============================
DB_CONFIG = {
    "host":     os.getenv("DB_HOST", "127.0.0.1"),
    "user":     os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "NewErp"),
}

API_URL            = os.getenv("ATTENDANCE_API_URL", "http://127.0.0.1:8000/api/attendance/import")
API_TOKEN          = os.getenv("ATTENDANCE_API_TOKEN", "")  # ضع التوكن في متغير بيئة (إن وُجد)
REQUEST_TIMEOUT_S  = int(os.getenv("REQUEST_TIMEOUT_S", "15"))

ZK_PORT            = int(os.getenv("ZK_PORT", "4370"))
ZK_TIMEOUT         = int(os.getenv("ZK_TIMEOUT", "12"))
POLL_INTERVAL_S    = int(os.getenv("POLL_INTERVAL_S", "5"))     # فترة بين الجولات
DEVICE_THREAD_GAP  = float(os.getenv("DEVICE_THREAD_GAP", "0.2"))

HEADERS = {"Accept": "application/json", "Content-Type": "application/json"}
if API_TOKEN:
    HEADERS["Authorization"] = f"Bearer {API_TOKEN}"

# =============================
# اللوج (Rotating)
# =============================
logger = logging.getLogger()
logger.setLevel(logging.INFO)
fh = RotatingFileHandler('zk_manager.log', maxBytes=5_000_000, backupCount=5, encoding='utf-8')
sh = logging.StreamHandler()
fmt = logging.Formatter('%(asctime)s %(levelname)s [%(name)s] %(message)s')
fh.setFormatter(fmt); sh.setFormatter(fmt)
logger.handlers = [fh, sh]

# =============================
# دوال مساعدة DB
# =============================
def db_conn():
    # تقدر تضيف connection_timeout=10, autocommit=False حسب الحاجة
    return mysql.connector.connect(**DB_CONFIG)

def fetch_active_devices():
    """
    نتوقع أن جدول devices يحتوي أعمدة:
      id, name, ip_address, port, last_sync, is_active,
      comm_key (INT/NULlable), force_udp (TINYINT), ommit_ping (TINYINT)
    """
    conn = db_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT id, name, ip_address, port, last_sync, is_active,
               COALESCE(comm_key, 0) AS comm_key,
               COALESCE(force_udp, 0) AS force_udp,
               COALESCE(ommit_ping, 1) AS ommit_ping
        FROM devices
        WHERE is_active = 1
        ORDER BY id ASC
    """)
    rows = cur.fetchall()
    cur.close(); conn.close()
    return rows

def update_device_status(device_id, is_online):
    conn = db_conn()
    cur = conn.cursor()
    cur.execute(
        "UPDATE devices SET is_online=%s, last_checked_at=NOW() WHERE id=%s",
        (1 if is_online else 0, device_id)
    )
    conn.commit()
    cur.close(); conn.close()

def update_device_last_sync(device_id, last_ts: dt.datetime):
    conn = db_conn()
    cur = conn.cursor()
    cur.execute(
        "UPDATE devices SET last_sync=%s, updated_at=NOW() WHERE id=%s",
        (last_ts, device_id)
    )
    conn.commit()
    cur.close(); conn.close()

def save_attendance_bulk(records):
    """
    records item:
      {
        "employee_id": int|str,
        "attendance_dt": datetime,
        "device_user_id": int|str,
        "device_id": int
      }
    """
    if not records:
        return

    conn = db_conn()
    cur = conn.cursor()
    sql = """
    INSERT IGNORE INTO attendances
      (employee_id, attendance_date, check_in, check_out,
       status, is_absent, notes, device_user_id, device_id,
       created_at, updated_at)
    VALUES (%s, %s, %s, NULL,
            'حاضر', 0, NULL, %s, %s,
            %s, %s)
    """
    now = dt.datetime.utcnow()  # الأفضل تخزين UTC
    data = []
    for r in records:
        adt = r["attendance_dt"]  # datetime
        if not adt:
            continue
        # خزّن تاريخ/وقت كما هو (تأكد من توقيت الجهاز خارجياً)
        data.append((
            r["employee_id"],
            adt.date(),
            adt.time(),          # TIME فقط — العمود مُعرّف TIME
            r["device_user_id"],
            r["device_id"],
            now, now
        ))

    if data:
        cur.executemany(sql, data)
        conn.commit()
    cur.close(); conn.close()

# =============================
# أدوات ZK
# =============================
def get_new_attendance(device_ip, port, zk_timeout, last_sync: dt.datetime | None,
                       password=0, force_udp=False, ommit_ping=True):
    """
    يحاول الاتصال مباشرةً بالمكتبة بدون فحص TCP مسبق.
    """
    zk = ZK(
        device_ip,
        port=port or ZK_PORT,
        timeout=zk_timeout or ZK_TIMEOUT,
        password=int(password or 0),
        force_udp=bool(force_udp),
        ommit_ping=bool(ommit_ping)
    )
    conn = zk.connect()
    conn.disable_device()
    try:
        logs = conn.get_attendance() or []
        if last_sync:
            logs = [x for x in logs if x.timestamp and x.timestamp > last_sync]
        return logs
    finally:
        try:
            conn.enable_device()
            conn.disconnect()
        except Exception:
            pass

def debounce_logs(logs, window_seconds=30):
    """
    إزالة “القرصات” المتقاربة زمنياً لنفس المستخدم على نفس الجهاز داخل نافذة زمنية.
    نفترض أن كل logs هنا من نفس الجهاز (نحن نستدعيها لكل جهاز).
    """
    by_user = defaultdict(list)
    for att in sorted(logs, key=lambda x: x.timestamp):
        by_user[att.user_id].append(att)

    cleaned = []
    for user_id, arr in by_user.items():
        last_kept = None
        for att in arr:
            if (last_kept is None) or ((att.timestamp - last_kept.timestamp) > timedelta(seconds=window_seconds)):
                cleaned.append(att)
                last_kept = att
            # غير ذلك: تجاهل لأنها within window
    return cleaned

# =============================
# معالجة جهاز واحد (Thread)
# =============================
def process_single_device(device_row, stop_event: Event):
    dev_id    = device_row["id"]
    name      = device_row.get("name") or f"Device-{dev_id}"
    ip        = device_row.get("ip_address")
    port      = device_row.get("port") or ZK_PORT
    last_sync = device_row.get("last_sync")  # datetime أو None

    # إعدادات البروتوكول لكل جهاز
    comm_key  = int(device_row.get("comm_key") or 0)
    force_udp = bool(device_row.get("force_udp") or 0)
    om_ping   = bool(device_row.get("ommit_ping") or 1)

    if not ip:
        logging.warning(f"[{name}] لا يوجد IP — سيتم تجاوزه.")
        return

    try:
        # المحاولة المباشرة للمكتبة (قد يكون UDP/Password مطلوب)
        raw_logs = get_new_attendance(ip, port, ZK_TIMEOUT, last_sync,
                                      password=comm_key, force_udp=force_udp, ommit_ping=om_ping)

        update_device_status(dev_id, True)

        if not raw_logs:
            logging.info(f"[{name}] لا توجد سجلات جديدة.")
            return

        debounced = debounce_logs(raw_logs, window_seconds=30)
        logging.info(f"[{name}] استلمنا {len(raw_logs)} سجل — بعد الديباونس: {len(debounced)}")

        to_db, to_api = [], []
        latest_ts = last_sync

        for att in debounced:
            ts = att.timestamp
            if latest_ts is None or (ts and ts > latest_ts):
                latest_ts = ts

            to_db.append({
                "employee_id": att.user_id,
                "attendance_dt": ts,
                "device_user_id": att.user_id,
                "device_id": dev_id,
            })

            to_api.append({
                "employee_id": att.user_id,
                "datetime": ts.strftime("%Y-%m-%d %H:%M:%S") if ts else None,
                "status": getattr(att, "status", None),
                "finger_type": getattr(att, "punch", None),
                "device_id": dev_id,
                "device_name": name,
            })

        save_attendance_bulk(to_db)
        logging.info(f"[{name}] تم حفظ {len(to_db)} سجل في قاعدة البيانات.")

        # رفع للـ API (اختياري)
        try:
            resp = requests.post(API_URL, headers=HEADERS, json={"records": to_api}, timeout=REQUEST_TIMEOUT_S)
            if resp.status_code == 200:
                logging.info(f"[{name}] ✅ تم رفع {len(to_api)} سجل إلى API.")
            else:
                logging.warning(f"[{name}] ❌ API {resp.status_code}: {resp.text[:300]}")
        except Exception as ex:
            logging.warning(f"[{name}] ⚠️ فشل الاتصال بالـ API: {ex}")

        if latest_ts:
            update_device_last_sync(dev_id, latest_ts)

    except ZKError as ze:
        logging.error(f"[{name}] ZKError: {ze}")
        update_device_status(dev_id, False)
    except Exception as ex:
        logging.exception(f"[{name}] خطأ غير متوقع: {ex}")
        update_device_status(dev_id, False)

# =============================
# الحلقة الرئيسية
# =============================
def run_forever():
    stop_event = Event()
    logging.info("🚀 بدء خدمة المراقبة لجميع الأجهزة (Multi-Device)")

    try:
        while not stop_event.is_set():
            devices = fetch_active_devices()
            logging.info(f"🎯 عدد الأجهزة المفعَّلة: {len(devices)}")
            if not devices:
                time.sleep(POLL_INTERVAL_S)
                continue

            threads = []
            for d in devices:
                t = Thread(target=process_single_device, args=(d, stop_event), daemon=True)
                t.start(); threads.append(t)
                time.sleep(DEVICE_THREAD_GAP)

            for t in threads:
                t.join()

            logging.info(f"✅ انتهت الجولة. انتظار {POLL_INTERVAL_S}s للجولة التالية.")
            time.sleep(POLL_INTERVAL_S)

    except KeyboardInterrupt:
        logging.info("🛑 تم الإيقاف يدويًا.")
    except Exception as ex:
        logging.exception(f"فشل غير متوقع في الحلقة الرئيسية: {ex}")

if __name__ == "__main__":
    run_forever()
