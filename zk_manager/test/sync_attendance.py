# sync_attendance.py
from zk_manager.test.device_manager import ZKDevice
import requests
import json
from datetime import datetime

class AttendanceSync:
    def __init__(self, device_ip):
        self.device = ZKDevice(device_ip)
        self.api_url = "http://127.0.0.1:8000/api"

    def sync_attendance(self):
        if not self.device.connect():
            return False
        
        try:
            attendance = self.device.device.get_attendance()
            logs = [{
                'user_id': log.user_id,
                'timestamp': str(log.timestamp),
                'status': log.status,
                'device_ip': self.device.ip
            } for log in attendance]

            if logs:
                response = requests.post(
                    f"{self.api_url}/attendance",
                    json={'data': logs},
                    headers={'Content-Type': 'application/json'}
                )
                if response.status_code == 200:
                    self.device.device.clear_attendance()  # مسح السجلات بعد المزامنة
                    return True
            return False
        except Exception as e:
            print(f"Attendance Sync Error: {str(e)}")
            return False
        finally:
            self.device.disconnect()