
from zk import ZK
import requests
import json  # للإضافة

conn = ZK('192.168.8.102', port=4370, timeout=5)

try:
    print("⌛ Connecting to device...")
    device = conn.connect()
    device.disable_device()
    print("✅ Device connected")

    print("⏳ Fetching attendance data...")
    attendance = device.get_attendance()
    logs = [{
        'user_id': log.user_id,
        'timestamp': str(log.timestamp),
        'status': log.status,
    } for log in attendance]

    print(f"📊 Found {len(logs)} attendance records")
    
    if logs:  # فقط إذا وجدت سجلات
        print("🚀 Sending to Laravel API...")
        headers = {'Content-Type': 'application/json'}
        response = requests.post(
            "http://127.0.0.1:8000/api/push-attendance",
            data=json.dumps({'data': logs, 'device_ip': '192.168.8.102'}),
            headers=headers
        )
        print(f"✅ Sent to Laravel. Status: {response.status_code}, Response: {response.text}")
    else:
        print("⚠️ No records to send")

    device.enable_device()
    device.disconnect()

except Exception as e:
    print(f"❌ Error: {str(e)}")
    if 'device' in locals():
        device.enable_device()
        device.disconnect()


        
# from zk import ZK
# import requests

# conn = ZK('192.168.8.100', port=4370, timeout=5)  # تغيير المنفذ إلى 4370

# try:
#     device = conn.connect()
#     device.disable_device()

#     attendance = device.get_attendance()
#     logs = []

#     for log in attendance:
#         logs.append({
#             'user_id': log.user_id,
#             'timestamp': str(log.timestamp),
#             'status': log.status,
#         })

#     # Send to Laravel API
#     response = requests.post("http://127.0.0.1:8000/api/push-attendance", json={
#         'data': logs,
#         'device_ip': '192.168.8.100'
#     })

#     print(f"✅ Sent {len(logs)} records to Laravel. Status: {response.status_code}")

#     device.enable_device()
#     device.disconnect()

# except Exception as e:
#     print(f"❌ Error: {e}")
