# // zk_manager/tt.py
from zk import ZK
import time
import logging
import json
import requests
import mysql.connector
from datetime import datetime
from threading import Thread, Event
from zk.exception import ZKError

# إعداد سجل التشغيل
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('zk_monitor.log'),
        logging.StreamHandler()
    ]
)

class RealTimeMonitor:
    def __init__(self, device_ip):
        self.device_ip = device_ip
        self.running = False
        self.stop_event = Event()
        self.last_attendance_count = 0
        self.last_user_count = 0

    def start(self):
        if not self.running:
            self.running = True
            self.stop_event.clear()
            Thread(target=self._monitor_loop, daemon=True).start()
            logging.info("🔴 بدأ خدمة المراقبة في الوقت الحقيقي")
        else:
            logging.info("🟢 الخدمة قيد التشغيل بالفعل")

    def stop(self):
        if self.running:
            self.running = False
            self.stop_event.set()
            logging.info("🟢 توقفت خدمة المراقبة")
        else:
            logging.info("🔴 الخدمة غير قيد التشغيل")

    def _monitor_loop(self):
        while not self.stop_event.is_set():
            conn = None
            try:
                conn = ZK(self.device_ip, port=4370, timeout=30)
                device = conn.connect()
                device.disable_device()

                attendance = device.get_attendance()
                self._display_attendance(attendance)

                users = device.get_users()
                self._display_users(users)

            except ZKError as e:
                logging.error(f"📛 خطأ في الاتصال: {str(e)}")
                time.sleep(30)
            except Exception as e:
                logging.error(f"📛 خطأ غير متوقع: {str(e)}", exc_info=True)
                time.sleep(60)
            finally:
                if conn:
                    try:
                        device.enable_device()
                        conn.disconnect()
                    except:
                        pass
                time.sleep(5)

    def _display_attendance(self, attendance):
        if len(attendance) > self.last_attendance_count:
            new_records = attendance[self.last_attendance_count:]
            logging.info(f"🆕 سجلات حضور جديدة: {len(new_records)}")

            laravel_payload = []

            for i, record in enumerate(new_records):
                print("\n" + "="*50)
                print(f"سجل الحضور #{i+1}")
                print("="*50)
                print(f"رقم الموظف: {record.user_id}")
                print(f"الوقت: {record.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"الحالة: {record.status}")
                if hasattr(record, 'punch'):
                    print(f"نوع البصمة: {record.punch}")

                save_attendance_to_db(record)

                laravel_payload.append({
                    "employee_id": record.user_id,
                    "datetime": record.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "status": record.status,
                    "finger_type": getattr(record, 'punch', None)
                })

            upload_to_laravel(laravel_payload)
            self.last_attendance_count = len(attendance)

    def _display_users(self, users):
        if len(users) != self.last_user_count:
            logging.info(f"👥 عدد المستخدمين: {len(users)}")
            print("\n" + "="*70)
            print(f"{'#':<3} | {'رقم المستخدم':<10} | {'الاسم':<20} | {'المجموعة':<8} | {'الحالة'}")
            print("="*70)

            for i, user in enumerate(users):
                status = "غير مفعل"
                if hasattr(user, 'enabled') and user.enabled:
                    status = "مفعل"
                print(f"{i+1:<3} | {user.user_id:<10} | {user.name[:20]:<20} | {getattr(user, 'group_id', ' '):<8} | {status}")

            print("="*70 + "\n")
            self.last_user_count = len(users)

# حفظ السجل في قاعدة بيانات MySQL

def save_attendance_to_db(record):
    conn = None
    try:
        conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="",
            database="NewErp"
        )
        cursor = conn.cursor()

        query = """
        INSERT INTO attendances (
            employee_id,
            attendance_date,
            check_in,
            device_user_id,
            created_at,
            updated_at
        ) VALUES (%s, %s, %s, %s, %s, %s)
        """

        now = datetime.now()

        values = (
            record.user_id,
            record.timestamp.date(),
            record.timestamp,
            record.user_id,
            now,
            now
        )

        cursor.execute(query, values)
        conn.commit()
        logging.info(f"✅ تم حفظ سجل الحضور للموظف {record.user_id}")

    except Exception as e:
        logging.error(f"❌ خطأ في الحفظ: {str(e)}")

    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()

# إرسال البيانات إلى Laravel API
def upload_to_laravel(records):
    url = 'http://127.0.0.1:8000/api/attendance/import'
    headers = {'Content-Type': 'application/json'}
    payload = {'records': records}

    try:
        response = requests.post(url, headers=headers, data=json.dumps(payload))
        if response.status_code == 200:
            print("✅ تم رفع السجلات إلى Laravel")
        else:
            print(f"❌ فشل رفع السجلات: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ خطأ في رفع البيانات: {e}")

# واجهة الأوامر
def command_interface(monitor):
    print("\n" + "="*50)
    print("نظام مراقبة ZKTeco - أوامر التحكم")
    print("="*50)
    print("start  ➜ بدء المراقبة")
    print("stop   ➜ إيقاف المراقبة")
    print("status ➜ عرض الحالة")
    print("reset  ➜ إعادة التعيين")
    print("exit   ➜ خروج")
    print("="*50)

    while True:
        try:
            cmd = input(">>> ").strip().lower()
            if cmd == 'start':
                monitor.start()
            elif cmd == 'stop':
                monitor.stop()
            elif cmd == 'status':
                status = "✅ قيد التشغيل" if monitor.running else "⛔ متوقف"
                print(f"الحالة: {status}")
            elif cmd == 'reset':
                monitor.last_attendance_count = 0
                monitor.last_user_count = 0
                print("تمت إعادة تعيين العدادات")
            elif cmd == 'exit':
                monitor.stop()
                break
            else:
                print("⛔ أمر غير معروف")
        except KeyboardInterrupt:
            monitor.stop()
            break
        except Exception as e:
            print(f"❌ خطأ: {str(e)}")

if __name__ == "__main__":
    DEVICE_IP = '192.168.8.100'  # عدله حسب عنوان جهاز البصمة
    monitor = RealTimeMonitor(DEVICE_IP)
    command_interface(monitor)
