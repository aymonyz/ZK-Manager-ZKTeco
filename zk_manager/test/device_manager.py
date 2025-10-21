# device_manager.py
from zk import ZK

class ZKDevice:
    def __init__(self, ip, port=4370, timeout=5):
        self.ip = ip
        self.port = port
        self.timeout = timeout
        self.conn = None
        self.device = None

    def connect(self):
        try:
            self.conn = ZK(self.ip, port=self.port, timeout=self.timeout)
            self.device = self.conn.connect()
            self.device.disable_device()
            return True
        except Exception as e:
            print(f"Connection Error: {str(e)}")
            return False

    def disconnect(self):
        if self.device:
            self.device.enable_device()
            self.device.disconnect()
        if self.conn:
            self.conn.disconnect()

    def get_device_info(self):
        if not self.device:
            return None
        return {
            'name': self.device.get_device_name(),
            'users_count': len(self.device.get_users()),
            'attendance_count': len(self.device.get_attendance())
        }