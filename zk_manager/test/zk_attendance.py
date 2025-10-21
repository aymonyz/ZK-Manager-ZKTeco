from .zk_device import ZKDevice
import requests
import json
from datetime import datetime, timedelta

class AttendanceSync:
    def __init__(self, device_ip, api_url):
        self.device_ip = device_ip
        self.api_url = api_url
        
    def sync(self):
        try:
            with ZKDevice(self.device_ip) as device:
                conn = device.connect()
                attendance = conn.get_attendance()
                
                if not attendance:
                    logger.warning("No attendance records found")
                    return False
                    
                # تصفية السجلات القديمة (آخر 30 يومًا)
                cutoff_date = datetime.now() - timedelta(days=30)
                filtered_logs = [
                    {
                        'employee_id': log.user_id,
                        'timestamp': log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                        'status': log.status,
                        'device_ip': self.device_ip
                    }
                    for log in attendance if log.timestamp >= cutoff_date
                ]
                
                response = requests.post(
                    f"{self.api_url}/attendance/sync",
                    json={'data': filtered_logs},
                    headers={'Content-Type': 'application/json'},
                    timeout=10
                )
                
                if response.status_code == 200:
                    conn.clear_attendance()
                    logger.info(f"Synced {len(filtered_logs)} records")
                    return True
                else:
                    logger.error(f"API Error: {response.text}")
                    return False
                    
        except Exception as e:
            logger.error(f"Sync failed: {str(e)}")
            return False

if __name__ == "__main__":
    sync = AttendanceSync('192.168.8.100', 'http://127.0.0.1:8000/api')
    sync.sync()