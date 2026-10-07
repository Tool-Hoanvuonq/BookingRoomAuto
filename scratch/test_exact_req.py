import requests
import json

url = "https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner?isIncludedNextYear=true"

# Let's test with requests and curl_cffi
headers = {
    "user-agent": "VinHMS/vinpearl_experience_android-6.2.2",
    "x-device-model": "Redmi 23078RKD5C",
    "vin3s-authorization": "https://vin3s.au.auth0.com/api/v2 bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJodHRwczovL3Zpbmdyb3VwLm5ldC92cF91dWlkIjoiZDJmMThjOWMtMWQxNy1jNDFjLWU2MzctZWZjNGFiMWUzNzRhIiwiZW1haWwiOiJzMDFuZ3V5ZW50aDE5NjhAZ21haWwuY29tIiwiZW1haWxfdmVyaWZpZWQiOnRydWUsInZnX2lkIjoiMDAwOTc3MzYyOSJ9.1jOEf6d5Holws8vHRuH2UbJ9r95CDbEhe84p0y2o_z0",
    "authorization": "bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJuYW1laWQiOiIyYWIwMTVhZC1jYjIzLTQzZGEtYTFjMy1iYTkyZGMwYTkzYzYiLCJzdWIiOiIyYWIwMTVhZC1jYjIzLTQzZGEtYTFjMy1iYTkyZGMwYTkzYzYiLCJyb2xlIjoiQ3VzdG9tZXIiLCJqdGkiOiI5MmM5YjcxNC0wM2M4LTQ5NmEtYWU1ZS1jNTlmYjc0MDIwZDEiLCJlbWFpbCI6InMwMW5ndXllbnRoMTk2OEBnbWFpbC5jb20iLCJ1bmlxdWVfbmFtZSI6InMwMW5ndXllbnRoMTk2OEBnbWFpbC5jb20iLCJ1c2VyX25hbWVfbG9naW4iOiJzMDFuZ3V5ZW50aDE5NjhAZ21haWwuY29tIiwiQ2hhbm5lbCI6Ik1PQklMRSIsIm5iZiI6MTc5MTM1NDUxNywiZXhwIjoxNzkxOTU5MzE3LCJpYXQiOjE3OTEzNTQ1MTcsImlzcyI6Imh0dHBzOi8vYm9va2luZy1pZGVudGl0eS1hcGkudmlucGVhcmwuY29tIiwiYXVkIjoiaHR0cHM6Ly9ib29raW5nLWlkZW50aXR5LWFwaS52aW5wZWFybC5jb20ifQ.3YXv5-QfBqIvWNrk9ik09dEVxEKHWkgX9InBgZXGRXY",
    "accept": "application/json",
    "content-type": "application/json; charset=UTF-8"
}

resp = requests.get(url, headers=headers)
print("Standard requests status:", resp.status_code)
print("Body:", resp.text)
