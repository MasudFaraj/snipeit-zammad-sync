import os
from datetime import datetime, date, timedelta
import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), 'integration.env'))

class DueAuditToZammad:
    # ... hier die __init__ und die Funktion update_next_audit_for_closed_tickets ...
    def __init__(self, snipe_url: str, snipe_token: str, zammad_url: str, zammad_token: str):
        self.snipe_url = snipe_url.rstrip('/')
        self.snipe_token = snipe_token
        self.zammad_url = zammad_url.rstrip('/')
        self.zammad_token = zammad_token
        
        # Snipe-IT Session
        self.snipe_session = requests.Session()
        self.snipe_session.headers.update({
            'Authorization': f'Bearer {self.snipe_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
        
        # Zammad Session (wird dynamisch angepasst)
        self.zammad_session = requests.Session()

    def update_next_audit_for_closed_tickets(self):
        """Setzt das next_audit_date für Assets, deren Tickets gestern abgeschlossen wurden, auf +24 Monate"""
        print("\nPrüfe abgeschlossene Tickets in Zammad (abgeschlossen am Vortag)...")
        headers = {
            'Authorization': f'Token token={self.zammad_token}',
            'Content-Type': 'application/json'
        }
        # Suchen Tickets mit Status 'closed'
        url = f"{self.zammad_url}/api/v1/tickets/search?query[state]=closed"    ###
        response = requests.get(url, headers=headers)
        #print("DEBUG Zammad-API Antwort:", response.text)     ###
        if response.status_code != 200:
            print(f"Fehler beim Abrufen der Tickets: {response.status_code}")
            return
        data = response.json()
        tickets = data if isinstance(data, list) else data.get('tickets') or data.get('results') or data.get('data') or []
        if not tickets:
            print("Keine abgeschlossenen Tickets gefunden!")
            return

        today = date.today()                 ###- timedelta(days=1)    
        for ticket in tickets:
            
            # Prüfen Abschlussdatum
            closed_at_str = ticket.get('last_close_at')
            if not closed_at_str:
                continue
            try:
                closed_at = datetime.strptime(closed_at_str[:10], '%Y-%m-%d').date()
                #print("Ticket", ticket["id"], "closed_at =", closed_at, "today =", today)
            except Exception:
                continue
            if closed_at != today:
                continue
            print("Ticket", ticket["id"], "closed_at =", closed_at, "today =", today)
            # Debug Ticket-Titel
            title = ticket.get('title', '')
            #print(f"Ticket {ticket['id']} Titel: {title}")

            # Extrahieren Asset-Tag aus dem Ticket-Titel
            import re
            m = re.search(r'\(([^)]+)\)', ticket.get('title', ''))
            if not m:
                print(f"Kein Asset-Tag in Titel '{title}' gefunden")
                continue
            asset_tag = m.group(1)
            # Holen Asset aus Snipe-IT
            asset_url = f"{self.snipe_url}/api/v1/hardware/bytag/{asset_tag}"
            asset_resp = self.snipe_session.get(asset_url)
            #print("DEBUG Zammad-API Antwort:", asset_resp.text)    ###
            if asset_resp.status_code != 200:
                print(f"Asset {asset_tag} nicht gefunden")
                continue

            asset = asset_resp.json()    ###.get('rows', [{}])[0]
            asset_id = asset.get('id')
            if not asset_id:
                continue
            print(f"Ticket {ticket['id']} gehört zu Asset {asset_tag} (ID {asset_id})")
            # Setzen next_audit_date auf heute + 24 Monate
            new_date = (date.today() + timedelta(days=730)).strftime('%Y-%m-%d')
            patch_url = f"{self.snipe_url}/api/v1/hardware/{asset_id}"       ###
            patch_data = {"next_audit_date": new_date}
            patch_resp = self.snipe_session.patch(patch_url, json=patch_data)
            if patch_resp.status_code in [200, 201]:
                print(f"Asset {asset_tag}: next_audit_date auf {new_date} gesetzt")
            else:
                print(f"Asset {asset_tag}: Fehler beim Setzen des Datums")
                print(f"Antwort: {patch_resp.status_code} - {patch_resp.text}")

if __name__ == "__main__":
    # initialize Client
    client = DueAuditToZammad(
        os.getenv('SNIPE_IT_URL'),
        os.getenv('SNIPE_IT_API_TOKEN'),
        os.getenv('ZAMMAD_URL'),
        os.getenv('ZAMMAD_API_TOKEN')
    )
    client.update_next_audit_for_closed_tickets()