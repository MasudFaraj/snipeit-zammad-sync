#!/usr/bin/env python3
"""
Snipe-IT Maintenance Integration für Audit-Benachrichtigungen
Erstellt Maintenance-Einträge in Snipe-IT für Assets, die für Audit fällig sind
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

class SnipeITMaintenanceClient:
    """Client for interacting with Snipe-IT API including Maintenance system"""
    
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
            # Methode 1: Offizielle due-or-overdue API
            url = f"{self.base_url}/api/v1/hardware/audit/due-or-overdue"
            response = self.session.get(url)
            response.raise_for_status()

            data = response.json()
            assets_due = []

            if data.get('status') == 'success' or 'total' in data or 'rows' in data:
                assets_due = data.get('rows', [])
                print(f"   {len(assets_due)} Assets von due-or-overdue API gefunden")

            # Methode 2: Zusätzlich nach neuen Assets suchen (heute hinzugefügt)
            new_assets = self.get_recently_added_assets()
            if new_assets:
                print(f"   {len(new_assets)} neue Assets (heute hinzugefügt) gefunden")
                # Duplikate vermeiden
                existing_ids = {asset.get('id') for asset in assets_due}
                for asset in new_assets:
                    if asset.get('id') not in existing_ids:
                        assets_due.append(asset)

            return assets_due

        except requests.exceptions.RequestException as e:
            print(f"Error connecting to Snipe-IT: {e}")
            return []

    def get_recently_added_assets(self) -> List[Dict]:
        """Get assets that were added today and might need immediate audit"""
        try:
            today = datetime.now().strftime('%Y-%m-%d')

            # Suche nach Assets, die heute erstellt wurden
            url = f"{self.base_url}/api/v1/hardware"
            params = {
                'limit': 100,
                'sort': 'created_at',
                'order': 'desc'
            }

            response = self.session.get(url, params=params)
            response.raise_for_status()

            data = response.json()
            recent_assets = []

            if 'rows' in data:
                for asset in data.get('rows', []):
                    created_at = asset.get('created_at', {}).get('date', '') if asset.get('created_at') else ''

                    # Prüfe ob heute erstellt
                    if created_at.startswith(today):
                        # Prüfe ob Asset ein Audit benötigt (kein last_audit_date)
                        if not asset.get('last_audit_date'):
                            recent_assets.append(asset)

            return recent_assets

        except requests.exceptions.RequestException as e:
            print(f"Error getting recent assets: {e}")
            return []
    
    def get_existing_maintenances(self, asset_id: int) -> List[Dict]:
        """Get existing maintenance records for an asset"""
        try:
            url = f"{self.base_url}/api/v1/maintenances"
            params = {
                'asset_id': asset_id,
                'limit': 50
            }
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            return data.get('rows', [])
            
        except requests.exceptions.RequestException as e:
            print(f"Error getting maintenances: {e}")
            return []
    
    def check_existing_audit_maintenance(self, asset_id: int) -> bool:
        """Check if there's already an open audit maintenance for this asset"""
        maintenances = self.get_existing_maintenances(asset_id)
        
        for maintenance in maintenances:
            # Prüfe auf offene Audit-Maintenance (ohne completion_date)
            if (maintenance.get('asset_maintenance_type') == 'Audit Required' and 
                not maintenance.get('completion_date')):
                return True
        
        return False
    
    def create_audit_maintenance(self, asset: Dict) -> Optional[Dict]:
        """Create a maintenance entry for audit requirement"""
        try:
            asset_id = asset.get('id')
            asset_tag = asset.get('asset_tag', 'Unknown')
            asset_name = asset.get('name', 'Unknown Asset')
            
            # Check if audit maintenance already exists
            if self.check_existing_audit_maintenance(asset_id):
                print(f"    Audit-Maintenance bereits vorhanden für {asset_tag}")
                return None
            
            # Prepare maintenance data
            maintenance_data = {
                "asset_id": asset_id,
                "name": f"Audit Required - {asset_name} ({asset_tag})",
                "asset_maintenance_type": "Audit Required",
                "start_date": datetime.now().strftime('%Y-%m-%d'),
                "notes": self.create_audit_notes(asset),
                "is_warranty": False
            }
            
            url = f"{self.base_url}/api/v1/maintenances"
            response = self.session.post(url, json=maintenance_data)
            
            if response.status_code in [200, 201]:
                print(f"   Audit-Maintenance erstellt für {asset_tag}")
                return response.json()
            else:
                print(f"   Fehler beim Erstellen: HTTP {response.status_code}")
                print(f"      Response: {response.text[:200]}...")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"   Request-Fehler: {e}")
            return None
    
    def create_audit_notes(self, asset: Dict) -> str:
        """Create detailed notes for the audit maintenance"""
        notes = f"""AUDIT ERFORDERLICH

Asset-Informationen:
- Asset-Tag: {asset.get('asset_tag', 'N/A')}
- Name: {asset.get('name', 'N/A')}
- Modell: {asset.get('model', {}).get('name', 'N/A') if asset.get('model') else 'N/A'}
- Seriennummer: {asset.get('serial', 'N/A')}
- Status: {asset.get('status_label', {}).get('name', 'N/A') if asset.get('status_label') else 'N/A'}

Standort & Zuweisung:
- Standort: {asset.get('location', {}).get('name', 'N/A') if asset.get('location') else 'N/A'}
- Zugewiesen an: {asset.get('assigned_to', {}).get('name', 'Nicht zugewiesen') if asset.get('assigned_to') else 'Nicht zugewiesen'}
- Abteilung: {asset.get('assigned_to', {}).get('department', {}).get('name', 'N/A') if asset.get('assigned_to', {}).get('department') else 'N/A'}

Audit-Informationen:
- Letztes Audit: {asset.get('last_audit_date', 'Nie')}
- Nächstes Audit fällig: {asset.get('next_audit_date', 'N/A')}

AUDIT-AUFGABEN:
☐ Asset physisch überprüfen
☐ Zustand dokumentieren
☐ Standort bestätigen
☐ Zuweisung verifizieren
☐ Audit in Snipe-IT durchführen

Automatisch erstellt am: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        return notes.strip()
    
    def get_maintenance_types(self) -> List[str]:
        """Get available maintenance types (for reference)"""
        # Standard Snipe-IT maintenance types
        return [
            "Maintenance",
            "Repair", 
            "Upgrade",
            "Software Support",
            "Hardware Support",
            "Configuration Change",
            "Audit Required"  # Custom type for audits
        ]

def main():
    """Main function to run the Snipe-IT maintenance integration"""
    print("🔧 Snipe-IT Maintenance Integration für Audits")
    print("=" * 60)
    print("Erstellt Maintenance-Einträge für Assets, die für Audit fällig sind.")
    print()
    
    # Check for required environment variables
    required_vars = ['SNIPE_IT_URL', 'SNIPE_IT_API_TOKEN']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"Fehlende Umgebungsvariablen: {', '.join(missing_vars)}")
        print("Bitte konfigurieren Sie integration.env")
        sys.exit(1)
    
    # Initialize client
    snipe_client = SnipeITMaintenanceClient(
        os.getenv('SNIPE_IT_URL'),
        os.getenv('SNIPE_IT_API_TOKEN')
    )
    
    print("Suche nach Assets, die für Audit fällig sind...")
    
    # Get assets due for audit
    assets_due = snipe_client.get_assets_due_for_audit()
    
    if not assets_due:
        print("Keine Assets für Audit fällig gefunden.")
        return
    
    print(f"{len(assets_due)} Asset(s) für Audit fällig gefunden:")
    
    maintenances_created = 0
    maintenances_skipped = 0
    
    for asset in assets_due:
        asset_tag = asset.get('asset_tag', 'Unknown')
        asset_name = asset.get('name', 'Unknown Asset')
        
        print(f"\nAsset: {asset_name} ({asset_tag})")
        
        # Create maintenance entry
        maintenance = snipe_client.create_audit_maintenance(asset)
        
        if maintenance:
            maintenances_created += 1
        else:
            maintenances_skipped += 1
    
    print(f"\n" + "=" * 60)
    print(f"ZUSAMMENFASSUNG:")
    print(f"   Assets gefunden: {len(assets_due)}")
    print(f"   Maintenances erstellt: {maintenances_created}")
    print(f"   Übersprungen (bereits vorhanden): {maintenances_skipped}")
    
    if maintenances_created > 0:
        print(f"\n Integration erfolgreich abgeschlossen!")
        print(f"Audit-Maintenances in Snipe-IT verfügbar unter:")
        print(f"{os.getenv('SNIPE_IT_URL')}/admin/maintenances")
        print(f"\nNächste Schritte:")
        print(f"  1. Öffnen Sie Snipe-IT → Admin → Asset Maintenances")
        print(f"  2. Führen Sie die Audits durch")
        print(f"  3. Markieren Sie Maintenances als abgeschlossen")
    else:
        print(f"\nKeine neuen Maintenances erstellt.")
        print(f"  Möglicherweise sind bereits Audit-Maintenances vorhanden.")

if __name__ == "__main__":
    main()
