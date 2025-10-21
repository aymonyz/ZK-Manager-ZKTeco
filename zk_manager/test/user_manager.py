# user_manager.py
from zk_manager.test.device_manager import ZKDevice
import requests

class UserSync:
    def __init__(self, device_ip):
        self.device = ZKDevice(device_ip)
        self.api_url = "http://127.0.0.1:8000/api"

    def sync_users_to_device(self, users_data):
        if not self.device.connect():
            return False
        
        try:
            for user in users_data:
                self.device.device.set_user(
                    uid=user['id'],
                    name=user['name'],
                    privilege=user.get('privilege', 0),
                    password=user.get('password', ''),
                    group_id=user.get('group_id', ''),
                    user_id=user['employee_id']
                )
            return True
        except Exception as e:
            print(f"User Sync Error: {str(e)}")
            return False
        finally:
            self.device.disconnect()

    def get_users_from_device(self):
        if not self.device.connect():
            return []
        
        try:
            users = self.device.device.get_users()
            return [{
                'uid': user.uid,
                'name': user.name,
                'user_id': user.user_id
            } for user in users]
        except Exception as e:
            print(f"Get Users Error: {str(e)}")
            return []
        finally:
            self.device.disconnect()