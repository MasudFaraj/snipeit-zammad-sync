#!/usr/bin/env python3
"""
Erzwungene Integration - läuft auch bei Zammad-Token-Problemen
"""

import os
import sys
import json
import requests
from datetime import datetime, date
from typing import List, Dict, Optional
from dotenv import load_dotenv

# Load environment variables from integration.env file
load_dotenv('integration.env')

class SnipeITClient:
    """Client for interacting with Snipe-IT API"""
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
    
    def get_assets_due_for_audit(self) -> List[Dict]:
        """Get assets that are due or overdue for audit"""
        try:
            # Use the API endpoint for assets due for audit
            url = f"{self.base_url}/api/v1/hardware/audit/due-or-overdue"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            # Snipe-IT kann verschiedene Response-Formate haben
            if data.get('status') == 'success' or 'total' in data or 'rows' in data:
                return data.get('rows', [])
            else:
                print(f"Error from Snipe-IT API: {data.get('messages', 'Unknown error')}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to Snipe-IT: {e}")
            return []

class ZammadClientForced:
    """Zammad Client der auch bei Token-Problemen versucht zu arbeiten"""
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Token token={api_token}',
            'Content-Type': 'application/json'
        })
    
    def create_ticket_forced(self, title: str, body: str, customer_email: str = None) -> bool:
        """Versucht ein Ticket zu erstellen, auch bei Token-Problemen"""
        try:
            url = f"{self.base_url}/api/v1/tickets"
            
            if not customer_email:
                customer_email = os.getenv('SYSTEM_EMAIL', 'system@company.com')
            
            print(f"Versuche Ticket zu erstellen: {title[:50]}...")
            
            # Verschiedene Authentifizierungs-Methoden versuchen
            auth_methods = [
                f'Token token={self.api_token}',
                f'Bearer {self.api_token}',
            ]
            
            for auth_method in auth_methods:
                headers = {
                    'Authorization': auth_method,
                    'Content-Type': 'application/json'
                }
                
                try:
                    group_name = os.getenv('ZAMMAD_TICKET_GROUP', 'Users')
                    ticket_data = {
                        "title": title,
                        "group": group_name,
                        "priority": "2 normal",
                        "state": "new",
                        "customer": customer_email,
                        "article": {
                            "subject": title,
                            "body": body,
                            "type": "note",
                            "internal": False
                        }
                    }
                    
                    response = requests.post(url, json=ticket_data, headers=headers, timeout=15)
                    
                    print(f"   Auth: {auth_method[:20]}... → HTTP {response.status_code}")
                    
                    if response.status_code in [200, 201]:
                        print(f"   Ticket erfolgreich erstellt!")
                        try:
                            result = response.json()
                            print(f"   Ticket ID: {result.get('id', 'Unknown')}")
                        except:
                            pass
                        return True
                    elif response.status_code == 422:
                        print(f"    Validierungsfehler: {response.text[:100]}...")
                        # Bei Validierungsfehlern andere Daten versuchen
                        continue
                    else:
                        print(f"   Fehler: {response.text[:100]}...")
                        
                except Exception as e:
                    print(f"   Request-Fehler: {e}")
                    continue
            
            # Fallback 2: Basic-Auth mit Login/Passwort (falls konfiguriert)
            basic_login = os.getenv('ZAMMAD_LOGIN')
            basic_password = os.getenv('ZAMMAD_PASSWORD')
            if basic_login and basic_password:
                try:
                    group_name = os.getenv('ZAMMAD_TICKET_GROUP', 'Users')
                    ticket_data = {
                        "title": title,
                        "group": group_name,
                        "priority": "2 normal",
                        "state": "new",
                        "customer": customer_email,
                        "article": {
                            "subject": title,
                            "body": body,
                            "type": "note",
                            "internal": False
                        }
                    }
                    response = requests.post(url, json=ticket_data, auth=(basic_login, basic_password), timeout=15)
                    print(f"   Auth: Basic {basic_login[:3]}*** → HTTP {response.status_code}")
                    if response.status_code in [200, 201]:
                        print(f"   Ticket erfolgreich erstellt (Basic-Auth)!")
                        try:
                            result = response.json()
                            print(f"   Ticket ID: {result.get('id', 'Unknown')}")
                        except:
                            pass
                        return True
                    else:
                        print(f"   Fehler (Basic-Auth): {response.text[:100]}...")
                except Exception as e:
                    print(f"   Request-Fehler (Basic-Auth): {e}")
            
            # Fallback: Ticket-Informationen in Datei speichern
            print(f"   Speichere Ticket-Info in Datei als Fallback...")
            self.save_ticket_to_file(title, body, customer_email)
            return False
            
        except Exception as e:
            print(f"Allgemeiner Fehler beim Ticket-Erstellen: {e}")
            self.save_ticket_to_file(title, body, customer_email)
            return False
    
    def save_ticket_to_file(self, title: str, body: str, customer_email: str):
        """Speichert Ticket-Informationen in eine Datei als Fallback"""
        try:
            os.makedirs('tickets_fallback', exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            filename = f"tickets_fallback/ticket_{timestamp}.txt"
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"ZAMMAD TICKET FALLBACK\n")
                f.write(f"=" * 50 + "\n")
                f.write(f"Erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Titel: {title}\n")
                f.write(f"Kunde: {customer_email}\n")
                f.write(f"\nBeschreibung:\n{body}\n")
            
            print(f"   Ticket-Info gespeichert: {filename}")
            
        except Exception as e:
            print(f"   Fehler beim Speichern: {e}")

def create_ticket_body(asset: Dict) -> str:
    """Create the ticket body with asset information"""
    def _as_dict(value):
        return value if isinstance(value, dict) else {}

    model = _as_dict(asset.get('model'))
    status_label = _as_dict(asset.get('status_label'))
    location = _as_dict(asset.get('location'))
    assigned_to = _as_dict(asset.get('assigned_to'))
    department = _as_dict(assigned_to.get('department'))

    body = f"""Ein Asset ist für ein Audit fällig und muss überprüft werden.

ASSET-INFORMATIONEN:
==================
Asset-Tag: {asset.get('asset_tag', 'N/A')}
Name: {asset.get('name', 'N/A')}
Modell: {model.get('name', 'N/A')}
Seriennummer: {asset.get('serial', 'N/A')}
Status: {status_label.get('name', 'N/A')}

STANDORT & ZUWEISUNG:
===================
Standort: {location.get('name', 'N/A')}
Zugewiesen an: {assigned_to.get('name', 'Nicht zugewiesen')}
Abteilung: {department.get('name', 'N/A')}

AUDIT-INFORMATIONEN:
==================
Letztes Audit: {asset.get('last_audit_date', 'Nie')}
Nächstes Audit fällig: {asset.get('next_audit_date', 'N/A')}

AKTIONEN:
========
☐ Asset physisch überprüfen
☐ Zustand dokumentieren
☐ Standort bestätigen
☐ Audit in Snipe-IT durchführen

Link zum Asset: {os.getenv('SNIPE_IT_URL', 'http://localhost:8080')}/hardware/{asset.get('id', '')}

Dieses Ticket wurde automatisch vom Snipe-IT Audit-System erstellt.
"""
    
    return body.strip()

def main():
    """Main function to run the forced integration"""
    print(" Snipe-IT zu Zammad Integration (Erzwungen)")
    print("=" * 60)
    print("Diese Version versucht auch bei Token-Problemen zu funktionieren.")
    print()
    
    # Check for required environment variables
    required_vars = ['SNIPE_IT_URL', 'SNIPE_IT_API_TOKEN', 'ZAMMAD_URL', 'ZAMMAD_API_TOKEN']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"Fehlende Umgebungsvariablen: {', '.join(missing_vars)}")
        print("Bitte konfigurieren Sie integration.env")
        sys.exit(1)
    
    # Initialize clients
    snipe_client = SnipeITClient(
        os.getenv('SNIPE_IT_URL'),
        os.getenv('SNIPE_IT_API_TOKEN')
    )
    
    zammad_client = ZammadClientForced(
        os.getenv('ZAMMAD_URL'),
        os.getenv('ZAMMAD_API_TOKEN')
    )
    
    print("Suche nach Assets, die für Audit fällig sind...")
    
    # Get assets due for audit
    assets_due = snipe_client.get_assets_due_for_audit()
    
    if not assets_due:
        print("Keine Assets für Audit fällig gefunden.")
        return
    
    print(f"{len(assets_due)} Asset(s) für Audit fällig gefunden:")
    
    tickets_created = 0
    fallback_files = 0
    
    for asset in assets_due:
        asset_tag = asset.get('asset_tag', 'Unknown')
        asset_name = asset.get('name', 'Unknown')
        
        print(f"\nAsset: {asset_name} ({asset_tag})")
        
        # Create ticket title and body
        title = f"Audit fällig: {asset_name} ({asset_tag})"
        body = create_ticket_body(asset)
        
        # Try to create ticket
        if zammad_client.create_ticket_forced(title, body):
            tickets_created += 1
        else:
            fallback_files += 1
    
    print(f"\n" + "=" * 60)
    print(f"ZUSAMMENFASSUNG:")
    print(f"   Assets gefunden: {len(assets_due)}")
    print(f"   Tickets erstellt: {tickets_created}")
    print(f"   Fallback-Dateien: {fallback_files}")
    
    if tickets_created > 0 and fallback_files == 0:
        print(f"Integration erfolgreich abgeschlossen!")
    elif tickets_created > 0 and fallback_files > 0:
        print(f"Teilweise erfolgreich: Einige Tickets konnten nicht erstellt werden (siehe Fallback-Dateien).")
    else:
        print(f"Keine Tickets erstellt - prüfen Sie die Logs oben.")
        print(f"Fallback-Dateien wurden in 'tickets_fallback/' erstellt.")

if __name__ == "__main__":
    main()
