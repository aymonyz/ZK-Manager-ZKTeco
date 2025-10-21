from zk import ZK
import time
import logging
from threading import Thread, Event
from zk.exception import ZKError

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

                # الحصول على سجلات الحضور
                current_attendance = device.get_attendance()
                self._display_attendance(current_attendance)

                # الحصول على المستخدمين
                current_users = device.get_users()
                self._display_users(current_users)

            except ZKError as e:
                logging.error(f"خطأ في الاتصال: {str(e)}")
                time.sleep(30)
            except Exception as e:
                logging.error(f"خطأ غير متوقع: {str(e)}")
                time.sleep(60)
            finally:
                if conn:
                    try:
                        device.enable_device()
                        conn.disconnect()
                    except:
                        pass
                time.sleep(5)

    # التصحيح: استخدم user_id بدلاً من employee_id
    def _display_attendance(self, attendance):
        if len(attendance) > self.last_attendance_count:
            new_records = attendance[self.last_attendance_count:]
            logging.info(f"سجلات حضور جديدة: {len(new_records)}")
            
            for i, record in enumerate(new_records):
                print("\n" + "="*50)
                print(f"سجل الحضور #{i+1}")
                print("="*50)
                print(f"رقم الموظف: {record.user_id}")  # التصحيح هنا
                print(f"الوقت: {record.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"الحالة: {record.status}")
                
                # السمات الاختيارية
                if hasattr(record, 'punch'):
                    print(f"نوع البصمة: {record.punch}")
                if hasattr(record, 'work_code'):
                    print(f"كود العمل: {record.work_code}")
                if hasattr(record, 'verify_type'):
                    print(f"نوع التحقق: {record.verify_type}")
                
                print("="*50 + "\n")
            
            self.last_attendance_count = len(attendance)

    # التصحيح: استخدم enable بدلاً من enabled
    def _display_users(self, users):
        if len(users) != self.last_user_count:
            logging.info(f"تم العثور على {len(users)} مستخدمين")
            
            for i, user in enumerate(users):
                print("\n" + "="*50)
                print(f"مستخدم #{i+1}")
                print("="*50)
                print(f"رقم المستخدم: {user.user_id}")
                print(f"الاسم: {user.name}")
                print(f"الامتياز: {user.privilege}")
                print(f"مفعل: {user.enable}")  # التصحيح هنا
                print("="*50 + "\n")
            
            self.last_user_count = len(users)

def command_interface(monitor):
    print("\n" + "="*50)
    print("نظام مراقبة أجهزة ZK - واجهة الأوامر")
    print("="*50)
    print("الأوامر:")
    print("  start - بدء خدمة المراقبة")
    print("  stop - إيقاف خدمة المراقبة")
    print("  status - عرض الحالة الحالية")
    print("  exit - الخروج من البرنامج")
    print("="*50 + "\n")

    while True:
        try:
            cmd = input(">>> ").strip().lower()
            
            if cmd == 'start':
                monitor.start()
            elif cmd == 'stop':
                monitor.stop()
            elif cmd == 'status':
                status = "قيد التشغيل" if monitor.running else "متوقف"
                print(f"\n[الحالة] خدمة المراقبة: {status}")
                print(f"[الجهاز] IP: {monitor.device_ip}\n")
            elif cmd == 'exit':
                monitor.stop()
                print("جارٍ الخروج من البرنامج...")
                break
            else:
                print("أمر غير صالح. الأوامر المتاحة: start, stop, status, exit")
                
        except KeyboardInterrupt:
            monitor.stop()
            print("\nجارٍ الخروج من البرنامج...")
            break
        except Exception as e:
            print(f"خطأ: {str(e)}")

if __name__ == "__main__":
    # التكوين - يمكنك تغيير هذه القيم
    DEVICE_IP = '192.168.8.100'
    
    monitor = RealTimeMonitor(DEVICE_IP)
    
    # بدء واجهة الأوامر في الخيط الرئيسي
    command_interface(monitor)