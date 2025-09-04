#!/usr/bin/env python3
"""
Detaillierte Suche nach dem spezifischen neuen Asset
Analysiert alle Maintenance-Einträge und findet den neuen Asset
"""

import os
import sys
import json
import requests
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional
from dotenv import load_dotenv

# Load environment variables from integration.env file
load_dotenv('integration.env')

class AssetFinder:
    """Detaillierter Asset-Finder"""
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
    
    def get_all_maintenances(self) -> List[Dict]:
        """Hole alle Maintenance-Einträge"""
        try:
            url = f"{self.base_url}/api/v1/maintenances"
            params = {
                'limit': 100,
                'sort': 'created_at',
                'order': 'desc'
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            return data.get('rows', [])
            
        except requests.exceptions.RequestException as e:
            print(f"Error getting maintenances: {e}")
            return []
    
    def analyze_maintenances(self):
        """Analysiere alle Maintenance-Einträge"""
        maintenances = self.get_all_maintenances()
        
        print(f"Analysiere {len(maintenances)} Maintenance-Einträge...")
        print()
        
        today = datetime.now().strftime('%Y-%m-%d')
        recent_maintenances = []
        
        for i, maintenance in enumerate(maintenances, 1):
            created_at = maintenance.get('created_at', {})
            if isinstance(created_at, dict):
                created_date = created_at.get('date', '')
            else:
                created_date = str(created_at) if created_at else ''
            
            name = maintenance.get('name', 'N/A')
            maintenance_type = maintenance.get('asset_maintenance_type', 'N/A')
            asset_info = maintenance.get('asset', {}) if maintenance.get('asset') else {}
            asset_tag = asset_info.get('asset_tag', 'N/A') if asset_info else 'N/A'
            completion_date = maintenance.get('completion_date', None)
            
            # Zeige die ersten 10 Einträge im Detail
            if i <= 10:
                print(f"Maintenance {i}:")
                print(f"   Name: {name}")
                print(f"   Typ: {maintenance_type}")
                print(f"   Asset-Tag: {asset_tag}")
                print(f"   Erstellt: {created_date}")
                print(f"   Abgeschlossen: {completion_date or 'Offen'}")
                print(f"   Status: {'OFFEN' if not completion_date else '✅ ABGESCHLOSSEN'}")
                print()
                
                # Heute erstellt?
                if created_date.startswith(today):
                    recent_maintenances.append(maintenance)
        
        if len(maintenances) > 10:
            print(f"... und {len(maintenances) - 10} weitere Einträge")
            print()
        
        print(f"ZUSAMMENFASSUNG:")
        print(f"   Gesamt Maintenances: {len(maintenances)}")
        print(f"   Heute erstellt: {len(recent_maintenances)}")
        
        return recent_maintenances
    
    def find_asset_by_maintenance(self, maintenance: Dict) -> Optional[Dict]:
        """Finde Asset-Details über Maintenance-Eintrag"""
        try:
            asset_info = maintenance.get('asset', {})
            if not asset_info:
                return None
            
            asset_id = asset_info.get('id')
            if not asset_id:
                return None
            
            # Hole detaillierte Asset-Informationen
            url = f"{self.base_url}/api/v1/hardware/{asset_id}"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            return data
            
        except Exception as e:
            print(f"Fehler beim Laden des Assets: {e}")
            return None
    
    def create_immediate_audit_maintenance(self, asset_id: int, asset_tag: str, asset_name: str) -> bool:
        """Erstelle sofortige Audit-Maintenance"""
        try:
            maintenance_data = {
                "asset_id": asset_id,
                "name": f"SOFORT-AUDIT - {asset_name} ({asset_tag})",
                "asset_maintenance_type": "Audit Required",
                "start_date": datetime.now().strftime('%Y-%m-%d'),
                "notes": f"""DRINGENDER AUDIT ERFORDERLICH

Dieses Asset wurde vor kurzem hinzugefügt/bearbeitet und benötigt eine sofortige Überprüfung!

Asset-Tag: {asset_tag}
Asset-Name: {asset_name}
Asset-ID: {asset_id}

SOFORTIGE AKTIONEN:
☐ Asset physisch lokalisieren
☐ Zustand überprüfen
☐ Standort bestätigen
☐ Zuweisung verifizieren
☐ Audit in Snipe-IT durchführen

Erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Priorität: HOCH
""",
                "is_warranty": False
            }
            
            url = f"{self.base_url}/api/v1/maintenances"
            response = self.session.post(url, json=maintenance_data)
            
            if response.status_code in [200, 201]:
                print(f"SOFORT-Audit-Maintenance erstellt für {asset_tag}")
                return True
            else:
                print(f"Fehler beim Erstellen: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            print(f"Fehler: {e}")
            return False

def main():
    """Hauptfunktion"""
    print("Detaillierte Asset-Suche über Maintenance-Einträge")
    print("=" * 60)
    print("Analysiert alle Maintenance-Einträge um den neuen Asset zu finden.")
    print()
    
    # Check configuration
    if not os.getenv('SNIPE_IT_URL') or not os.getenv('SNIPE_IT_API_TOKEN'):
        print("Snipe-IT Konfiguration fehlt in integration.env")
        sys.exit(1)
    
    # Initialize finder
    finder = AssetFinder(
        os.getenv('SNIPE_IT_URL'),
        os.getenv('SNIPE_IT_API_TOKEN')
    )
    
    # Analysiere Maintenances
    recent_maintenances = finder.analyze_maintenances()
    
    # Interaktive Asset-Auswahl
    print("\n" + "=" * 60)
    print("INTERAKTIVE ASSET-AUSWAHL")
    print("=" * 60)
    
    # Frage nach Asset-Tag oder ID
    asset_input = input("Geben Sie Asset-Tag oder Asset-ID ein (oder Enter für automatische Suche): ").strip()
    
    if asset_input:
        # Versuche Asset direkt zu finden
        try:
            # Prüfe ob es eine Nummer ist (Asset-ID)
            if asset_input.isdigit():
                asset_id = int(asset_input)
                url = f"{finder.base_url}/api/v1/hardware/{asset_id}"
            else:
                # Suche nach Asset-Tag
                url = f"{finder.base_url}/api/v1/hardware/bytag/{asset_input}"
            
            response = finder.session.get(url)
            
            if response.status_code == 200:
                asset_data = response.json()
                asset_tag = asset_data.get('asset_tag', 'Unknown')
                asset_name = asset_data.get('name', 'Unknown')
                asset_id = asset_data.get('id')
                
                print(f"\nAsset gefunden:")
                print(f"   Tag: {asset_tag}")
                print(f"   Name: {asset_name}")
                print(f"   ID: {asset_id}")
                print(f"   Letztes Audit: {asset_data.get('last_audit_date', 'Nie')}")
                
                create = input(f"\nSofort-Audit-Maintenance für {asset_tag} erstellen? (j/n): ").lower()
                if create == 'j':
                    if finder.create_immediate_audit_maintenance(asset_id, asset_tag, asset_name):
                        print(f"\nErfolgreich! Öffnen Sie: {os.getenv('SNIPE_IT_URL')}/admin/maintenances")
                    else:
                        print(f"\nFehler beim Erstellen der Maintenance")
            else:
                print(f"\nAsset '{asset_input}' nicht gefunden")
                
        except Exception as e:
            print(f"\nFehler bei der Asset-Suche: {e}")
    
    else:
        print("\nTIPP: Schauen Sie in Snipe-IT nach dem Asset-Tag oder der ID")
        print(f"   URL: {os.getenv('SNIPE_IT_URL')}/admin/maintenances")
        print("   Dann führen Sie dieses Script nochmal aus und geben den Asset-Tag ein.")

if __name__ == "__main__":
    main()
