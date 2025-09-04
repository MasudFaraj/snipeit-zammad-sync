import os, requests
from dotenv import load_dotenv

load_dotenv('integration.env')
base = os.getenv('SNIPE_IT_URL', 'http://localhost:8080').rstrip('/')
token = os.getenv('SNIPE_IT_API_TOKEN')

session = requests.Session()
session.headers.update({
    'Authorization': f'Bearer {token}',
    'Accept': 'application/json',
    'Content-Type': 'application/json',
})

# 1) Overdue-Assets holen
resp = session.get(f'{base}/api/v1/hardware/audit/overdue')
resp.raise_for_status()
rows = resp.json().get('rows', [])
print(f'Overdue Assets: {len(rows)}')

cleared, failed = 0, []
for asset in rows:
    asset_id = asset['id']

    # 2) next_audit_date löschen – zuerst mit null, fallback: leerer String
    r = session.patch(f'{base}/api/v1/hardware/{asset_id}', json={'next_audit_date': None})
    if r.status_code != 200:
        r2 = session.patch(f'{base}/api/v1/hardware/{asset_id}', json={'next_audit_date': ''})
        if r2.status_code != 200:
            failed.append((asset_id, r2.status_code, r2.text[:120]))
            continue
    cleared += 1

print(f'Cleared next_audit_date: {cleared}/{len(rows)}')
if failed:
    print('Failed examples:', failed[:5])