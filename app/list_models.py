import os

import requests
from dotenv import load_dotenv

load_dotenv()

response = requests.get(
    f"{os.getenv('LLM_BASE_URL')}/models",
    headers={"Authorization": f"Bearer {os.getenv('LLM_API_KEY')}"},
    timeout=30,
)
print("Status:", response.status_code)

if response.ok:
    for model_id in sorted(m["id"] for m in response.json()["data"]):
        print(model_id)
else:
    print(response.text) 