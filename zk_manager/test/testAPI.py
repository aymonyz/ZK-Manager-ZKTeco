import requests

url = "http://127.0.0.1:8000/api/attendance/import"
headers = {
    "Content-Type": "application/json",
    "Accept": "application/json"
}
response = requests.post(url, json=payload, headers=headers)

payload = {
    "records": [
        {
            "employee_id": 1,
            "datetime": "2025-08-28T09:00:00"
        }
    ]
}

response = requests.post(url, json=payload)

print("Status Code:", response.status_code)
print("Raw Response:", response.text)  # اطبع الرد الخام

# ثم حاول تحويله إلى JSON فقط إن كانت الحالة ناجحة
if response.status_code == 200:
    print("✅ JSON Response:", response.json())
else:
    print("Status Code:", response.status_code)
    print("Text:", response.text)

    print("❌ لم يتم إرجاع JSON صحيح")
