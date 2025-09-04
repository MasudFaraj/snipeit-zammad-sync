#!/usr/bin/env python3
"""
Erstellt Zammad-Tickets für alle Assets, die in "Due for Audit" stehen
Robuste Version mit mehreren Authentifizierungs-Methoden
"""

import os
import sys
import json
import requests
import time
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional
from dotenv import load_dotenv

# Load environment variables from integration.env file
load_dotenv(os.path.join(os.path.dirname(__file__), 'integration.env'))

class DueAuditToZammad:
    """Erstellt Zammad-Tickets für fällige Audits"""
    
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
    
    def get_due_for_audit_assets(self) -> List[Dict]:
        """Hole alle Assets, die für Audit fällig sind"""
        try:
            url = f"{self.snipe_url}/api/v1/hardware/audit/due-or-overdue"
            response = self.snipe_session.get(url)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success' or 'total' in data or 'rows' in data:
                assets = data.get('rows', [])    ###
            
                print(f"{len(assets)} Assets für Audit fällig gefunden")
                return assets
            else:
                print(f"Snipe-IT API Fehler: {data.get('messages', 'Unknown error')}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"Snipe-IT Verbindungsfehler: {e}")
            return []
    
    def test_zammad_auth_methods(self) -> Optional[str]:
        """Teste verschiedene Zammad-Authentifizierungs-Methoden"""
        print("Teste Zammad-Authentifizierung...")
        
        auth_methods = [
            ("Token token=", f'Token token={self.zammad_token}'),
            ("Bearer", f'Bearer {self.zammad_token}'),
        ]
        
        for method_name, auth_header in auth_methods:
            try:
                headers = {
                    'Authorization': auth_header,
                    'Content-Type': 'application/json'
                }
                
                # Test mit /api/v1/users/me
                url = f"{self.zammad_url}/api/v1/users/me"
                response = requests.get(url, headers=headers, timeout=10)
                
                if response.status_code == 200:
                    print(f"   {method_name} funktioniert!")
                    return auth_header
                else:
                    print(f"   {method_name}: HTTP {response.status_code}")
                    
            except Exception as e:
                print(f"   {method_name}: {e}")
        
        print("   Alle Authentifizierungs-Methoden fehlgeschlagen")
        return None
    
    def create_zammad_ticket(self, asset: Dict, auth_header: str) -> Optional[Dict]:
        """Erstelle ein Zammad-Ticket für einen Asset"""
        try:
            asset_tag = asset.get('asset_tag', 'Unknown')
            asset_name = asset.get('name', 'Unknown Asset')
            asset_id = asset.get('id', 'Unknown')
            
            # Ticket-Titel und -Inhalt
            title = f"Audit fällig: {asset_name} ({asset_tag})"
            body = self.create_ticket_body(asset)
            
            # Ticket-Daten
            ticket_data = {
                "title": title,
                "group": "Users", 
                "priority": "2 normal",
                "state": "new",
                "customer": os.getenv('SYSTEM_EMAIL', 'system@company.com'),
                "article": {
                    "subject": title,
                    "body": body,
                    "type": "note",
                    "internal": False
                }
            }
            
            headers = {
                'Authorization': auth_header,
                'Content-Type': 'application/json'
            }
            
            url = f"{self.zammad_url}/api/v1/tickets"
            response = requests.post(url, json=ticket_data, headers=headers, timeout=15)
            
            if response.status_code in [200, 201]:
                try:
                    result = response.json()
                    ticket_id = result.get('id', 'Unknown')
                    print(f"   Ticket #{ticket_id} erstellt für {asset_tag}")
                    return result
                except:
                    print(f"   Ticket erstellt für {asset_tag} (JSON Parse Error)")
                    return {"id": "unknown", "title": title}
            else:
                print(f"   {asset_tag}: HTTP {response.status_code}")
                if response.status_code == 429:
                    print(f"      API-Limit erreicht - Pause erforderlich")
                    return "rate_limit"
                else:
                    print(f"    Response: {response.text[:100]}...")
                return None
                
        except Exception as e:
            print(f"   {asset.get('asset_tag', 'Unknown')}: {e}")
            return None
    
    def create_ticket_body(self, asset: Dict) -> str:
        """Erstelle Ticket-Inhalt mit Asset-Informationen"""
        body = f"""Ein Asset ist für ein Audit fällig und muss überprüft werden.

ASSET-INFORMATIONEN:
==================
Asset-Tag: {asset.get('asset_tag', 'N/A')}
Name: {asset.get('name', 'N/A')}
ID: {asset.get('id', 'N/A')}
Modell: {asset.get('model', {}).get('name', 'N/A') if asset.get('model') else 'N/A'}
Seriennummer: {asset.get('serial', 'N/A')}
Status: {asset.get('status_label', {}).get('name', 'N/A') if asset.get('status_label') else 'N/A'}

STANDORT & ZUWEISUNG:
===================
Standort: {asset.get('location', {}).get('name', 'N/A') if asset.get('location') else 'N/A'}
Zugewiesen an: {asset.get('assigned_to', {}).get('name', 'Nicht zugewiesen') if asset.get('assigned_to') else 'Nicht zugewiesen'}
Abteilung: {asset.get('assigned_to', {}).get('department', {}).get('name', 'N/A') if asset.get('assigned_to') and asset.get('assigned_to', {}).get('department') else 'N/A'}

AUDIT-INFORMATIONEN:
==================
Letztes Audit: {asset.get('last_audit_date', 'Nie')}
Nächstes Audit fällig: {asset.get('next_audit_date', 'N/A')}
Audit überfällig seit: {self.calculate_overdue_days(asset.get('next_audit_date'))}

AKTIONEN:
========
☐ Asset physisch überprüfen
☐ Zustand dokumentieren
☐ Standort bestätigen
☐ Zuweisung verifizieren
☐ Audit in Snipe-IT durchführen

LINKS:
=====
Asset in Snipe-IT: {self.snipe_url}/hardware/{asset.get('id', '')}
Audit durchführen: {self.snipe_url}/hardware/{asset.get('id', '')}/audit

Dieses Ticket wurde automatisch vom Snipe-IT Audit-System erstellt.
Erstellt am: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        return body.strip()
    
    def calculate_overdue_days(self, next_audit_date: str) -> str:
        """Berechne wie viele Tage das Audit überfällig ist"""
        if not next_audit_date or next_audit_date == 'N/A':
            return "Unbekannt"
        
        try:      ###
            audit_date = datetime.strptime(next_audit_date, '%Y-%m-%d').date()
            today = date.today()
            overdue_days = (today - audit_date).days
            
            if overdue_days > 0:
                return f"{overdue_days} Tag(e)"
            else:
                return "Nicht überfällig"
        except:
            return "Unbekannt"
    
    def save_ticket_fallback(self, asset: Dict, title: str, body: str):
        """Speichere Ticket-Info als Fallback"""
        try:
            os.makedirs('zammad_tickets_fallback', exist_ok=True)
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            asset_tag = asset.get('asset_tag', 'unknown').replace('/', '_')
            filename = f"zammad_tickets_fallback/ticket_{asset_tag}_{timestamp}.txt"
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(f"ZAMMAD TICKET FALLBACK\n")
                f.write(f"=" * 50 + "\n")
                f.write(f"Asset-Tag: {asset.get('asset_tag', 'N/A')}\n")
                f.write(f"Erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Titel: {title}\n")
                f.write(f"\nInhalt:\n{body}\n")
            
            print(f"   Fallback gespeichert: {filename}")
            
        except Exception as e:
            print(f"   Fallback-Fehler: {e}")
        
    def update_next_audit_for_closed_tickets(self):
        """Setzt das next_audit_date für Assets mit abgeschlossenen Tickets auf +24 Monate"""
        print("\nPrüfe abgeschlossene Tickets in Zammad...")
        headers = {
            'Authorization': f'Token token={self.zammad_token}',
            'Content-Type': 'application/json'
        }
        # Suche Tickets mit Status 'closed' und Betreff 'Audit fällig'
        url = f"{self.zammad_url}/api/v1/tickets/search?query=state:closed OR title:'Audit fällig'"
        response = requests.get(url, headers=headers)
        print("DEBUG Zammad-API Antwort:", response.text)  ##<--- Debug-Ausgabe
        if response.status_code != 200:
            print(f"Fehler beim Abrufen der Tickets: {response.status_code}")
            return
        data = response.json()
        # Passe hier das Parsing an, z.B.:
        tickets = data if isinstance(data, list) else data.get('tickets') or data.get('results') or data.get('data') or []
        if not tickets:
            print("Keine abgeschlossenen Tickets gefunden!")
            return
        
        for ticket in tickets:
            # Extrahiere Asset-ID aus dem Ticket-Titel
            import re
            m = re.search(r'\((\w+)\)', ticket.get('title', ''))
            if not m:
                continue
            asset_tag = m.group(1)
            # Holen Asset aus Snipe-IT
            asset_url = f"{self.snipe_url}/api/v1/hardware/bytag/{asset_tag}"
            asset_resp = self.snipe_session.get(asset_url)
            if asset_resp.status_code != 200:
                print(f"Asset {asset_tag} nicht gefunden")
                continue
            asset = asset_resp.json().get('rows', [{}])[0]
            asset_id = asset.get('id')
            if not asset_id:
                continue
            # Setzen next_audit_date auf heute + 24 Monate
            new_date = (date.today() + timedelta(days=730)).strftime('%Y-%m-%d')
            patch_url = f"{self.snipe_url}/api/v1/hardware/{asset_id}"
            patch_data = {"next_audit_date": new_date}
            patch_resp = self.snipe_session.patch(patch_url, json=patch_data)
            if patch_resp.status_code in [200, 201]:
                print(f"Asset {asset_tag}: next_audit_date auf {new_date} gesetzt")
            else:
                print(f"Asset {asset_tag}: Fehler beim Setzen des Datums")
                print(f"Antwort: {patch_resp.status_code} - {patch_resp.text}")

def main():
    """Hauptfunktion"""
    print("Due for Audit → Zammad Tickets")
    print("=" * 60)
    print("Erstellt Zammad-Tickets für alle Assets, die für Audit fällig sind")
    print()
    
    # Check configuration
    required_vars = ['SNIPE_IT_URL', 'SNIPE_IT_API_TOKEN', 'ZAMMAD_URL', 'ZAMMAD_API_TOKEN']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"Fehlende Umgebungsvariablen: {', '.join(missing_vars)}")
        print("Bitte konfigurieren Sie integration.env")
        sys.exit(1)
    
    # Initializen client
    client = DueAuditToZammad(
        os.getenv('SNIPE_IT_URL'),
        os.getenv('SNIPE_IT_API_TOKEN'),
        os.getenv('ZAMMAD_URL'),
        os.getenv('ZAMMAD_API_TOKEN')
    )
    
    # Holen fällige Assets
    due_assets = client.get_due_for_audit_assets()
    
    if not due_assets:
        print("Keine Assets für Audit fällig gefunden.")
        return
    
    print(f"{len(due_assets)} Asset(s) für Audit fällig")
    
    # Test Zammad-Authentifizierung
    auth_header = client.test_zammad_auth_methods()
    
    if not auth_header:
        print("\nZammad-Authentifizierung fehlgeschlagen!")
        print("Erstelle Fallback-Dateien für alle Tickets...")
        
        for asset in due_assets:
            asset_tag = asset.get('asset_tag', 'Unknown')
            asset_name = asset.get('name', 'Unknown')
            title = f"Audit fällig: {asset_name} ({asset_tag})"
            body = client.create_ticket_body(asset)
            
            print(f"{asset_name} ({asset_tag})")
            client.save_ticket_fallback(asset, title, body)
        
        print(f"\nAlle Ticket-Informationen in 'zammad_tickets_fallback/' gespeichert")
        print("Beheben Sie die Zammad-Token-Probleme und versuchen Sie es erneut")
        return
    
    print(f"Zammad-Authentifizierung erfolgreich!")
    print(f"\nErstelle Tickets für {len(due_assets)} Assets...")
    
    # Konfiguration
    batch_size = 10  # Tickets pro Batch
    delay_between_batches = 3  # Sekunden Pause zwischen Batches
    
    tickets_created = 0
    tickets_failed = 0
    rate_limited = False
    
    for i, asset in enumerate(due_assets, 1):
        asset_tag = asset.get('asset_tag', 'Unknown')
        asset_name = asset.get('name', 'Unknown')
        
        print(f"\n{i}/{len(due_assets)}: {asset_name} ({asset_tag})")
        
        result = client.create_zammad_ticket(asset, auth_header)
        
        if result == "rate_limit":
            print(f"API-Limit erreicht nach {tickets_created} Tickets")
            rate_limited = True
            break
        elif result:
            tickets_created += 1
        else:
            tickets_failed += 1
            # Fallback speichern
            title = f"Audit fällig: {asset_name} ({asset_tag})"
            body = client.create_ticket_body(asset)
            client.save_ticket_fallback(asset, title, body)
        
        # Pause zwischen Batches
        if i % batch_size == 0 and i < len(due_assets):
            print(f"   Pause nach {i} Assets...")
            time.sleep(delay_between_batches)
    
    print(f"\n" + "=" * 60)
    print(f"ERGEBNIS:")
    print(f"Assets gefunden: {len(due_assets)}")
    print(f"Tickets erstellt: {tickets_created}")
    print(f"Fehlgeschlagen: {tickets_failed}")
    
    if rate_limited:
        print(f"   API-Limit erreicht - nicht alle Tickets erstellt")
        print(f"   Führen Sie das Script später nochmal aus für die restlichen Assets")
    
    if tickets_created > 0:
        print(f"\nTickets erfolgreich erstellt!")
        print(f"Öffnen Sie Zammad: {os.getenv('ZAMMAD_URL')}")
        print(f"Suchen Sie nach: 'Audit fällig'")
    
    if tickets_failed > 0:
        print(f"\nFallback-Dateien erstellt für fehlgeschlagene Tickets")
        print(f"Ordner: zammad_tickets_fallback/")

    
    # Update next audit
    client.update_next_audit_for_closed_tickets()

if __name__ == "__main__":
    main()

