#!/usr/bin/env python3
"""
Findet ALLE Assets, die ein Audit benötigen - inklusive neue Assets
Erweiterte Version die auch Assets ohne Audit-Datum erkennt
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

class ComprehensiveAuditFinder:
    """Umfassender Audit-Finder für alle Assets"""
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
    
    def get_all_assets_needing_audit(self) -> List[Dict]:
        """Findet ALLE Assets, die ein Audit benötigen"""
        all_audit_assets = []
        
        print("Suche nach Assets, die Audit benötigen...")
        
        # Methode 1: Offizielle due-or-overdue API
        due_assets = self.get_officially_due_assets()
        if due_assets:
            print(f"   {len(due_assets)} Assets von offizieller API")
            all_audit_assets.extend(due_assets)
        
        # Methode 2: Assets ohne Audit-Datum
        no_audit_assets = self.get_assets_without_audit()
        if no_audit_assets:
            print(f"   {len(no_audit_assets)} Assets ohne Audit-Datum")
            # Duplikate vermeiden
            existing_ids = {asset.get('id') for asset in all_audit_assets}
            for asset in no_audit_assets:
                if asset.get('id') not in existing_ids:
                    all_audit_assets.append(asset)
        
        # Methode 3: Kürzlich erstellte Assets
        recent_assets = self.get_recent_assets()
        if recent_assets:
            print(f"   {len(recent_assets)} kürzlich erstellte Assets")
            existing_ids = {asset.get('id') for asset in all_audit_assets}
            for asset in recent_assets:
                if asset.get('id') not in existing_ids:
                    all_audit_assets.append(asset)
        
        return all_audit_assets
    
    def get_officially_due_assets(self) -> List[Dict]:
        """Hole Assets von der offiziellen due-or-overdue API"""
        try:
            url = f"{self.base_url}/api/v1/hardware/audit/due-or-overdue"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success' or 'total' in data or 'rows' in data:
                return data.get('rows', [])
            return []
                
        except requests.exceptions.RequestException as e:
            print(f"    Offizielle API Fehler: {e}")
            return []
    
    def get_assets_without_audit(self) -> List[Dict]:
        """Hole Assets, die noch nie ein Audit hatten"""
        try:
            url = f"{self.base_url}/api/v1/hardware"
            params = {
                'limit': 200,  # Mehr Assets laden
                'sort': 'created_at',
                'order': 'desc'
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            assets_without_audit = []
            
            for asset in data.get('rows', []):
                last_audit = asset.get('last_audit_date')
                # Asset hat noch nie ein Audit gehabt
                if not last_audit or last_audit == 'Nie' or last_audit == '':
                    assets_without_audit.append(asset)
            
            return assets_without_audit
            
        except requests.exceptions.RequestException as e:
            print(f"    Assets ohne Audit Fehler: {e}")
            return []
    
    def get_recent_assets(self) -> List[Dict]:
        """Hole Assets der letzten 7 Tage"""
        try:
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
            
            # Letzten 7 Tage
            cutoff_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            
            for asset in data.get('rows', []):
                created_at = asset.get('created_at', {})
                if isinstance(created_at, dict):
                    created_date = created_at.get('date', '')
                else:
                    created_date = str(created_at) if created_at else ''
                
                # Asset der letzten 7 Tage
                if created_date >= cutoff_date:
                    recent_assets.append(asset)
            
            return recent_assets
            
        except requests.exceptions.RequestException as e:
            print(f"    Kürzliche Assets Fehler: {e}")
            return []
    
    def check_existing_maintenance(self, asset_id: int) -> bool:
        """Prüfe ob bereits Audit-Maintenance vorhanden"""
        try:
            url = f"{self.base_url}/api/v1/maintenances"
            params = {'asset_id': asset_id, 'limit': 10}
            response = self.session.get(url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                maintenances = data.get('rows', [])
                
                for maintenance in maintenances:
                    if (maintenance.get('asset_maintenance_type') == 'Audit Required' and 
                        not maintenance.get('completion_date')):
                        return True
            
            return False
            
        except Exception as e:
            return False
    
    def create_audit_maintenance(self, asset: Dict) -> bool:
        """Erstelle Audit-Maintenance für Asset"""
        try:
            asset_id = asset.get('id')
            asset_tag = asset.get('asset_tag', 'Unknown')
            asset_name = asset.get('name', 'Unknown Asset')
            
            # Prüfe ob bereits vorhanden
            if self.check_existing_maintenance(asset_id):
                return False
            
            # Bestimme Priorität basierend auf Asset-Alter
            created_at = asset.get('created_at', {})
            if isinstance(created_at, dict):
                created_date = created_at.get('date', '')
            else:
                created_date = str(created_at) if created_at else ''
            
            today = datetime.now().strftime('%Y-%m-%d')
            is_new = created_date.startswith(today)
            
            maintenance_data = {
                "asset_id": asset_id,
                "name": f"{'NEU' if is_new else ''} Audit - {asset_name} ({asset_tag})",
                "asset_maintenance_type": "Audit Required",
                "start_date": datetime.now().strftime('%Y-%m-%d'),
                "notes": self.create_audit_notes(asset, is_new),
                "is_warranty": False
            }
            
            url = f"{self.base_url}/api/v1/maintenances"
            response = self.session.post(url, json=maintenance_data)
            
            if response.status_code in [200, 201]:
                return True
            else:
                print(f"   Fehler für {asset_tag}: HTTP {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   Fehler für {asset.get('asset_tag', 'Unknown')}: {e}")
            return False
    
    def create_audit_notes(self, asset: Dict, is_new: bool = False) -> str:
        """Erstelle Audit-Notizen"""
        priority = "HOCH (NEUES ASSET)" if is_new else " Normal"
        
        notes = f"""{'NEUES ASSET - SOFORT-AUDIT' if is_new else 'AUDIT ERFORDERLICH'}

PRIORITÄT: {priority}

ASSET-INFORMATIONEN:
==================
Asset-Tag: {asset.get('asset_tag', 'N/A')}
Name: {asset.get('name', 'N/A')}
ID: {asset.get('id', 'N/A')}
Modell: {asset.get('model', {}).get('name', 'N/A') if asset.get('model') else 'N/A'}
Seriennummer: {asset.get('serial', 'N/A')}
Status: {asset.get('status_label', {}).get('name', 'N/A') if asset.get('status_label') else 'N/A'}

ZEITINFORMATIONEN:
================
Erstellt: {asset.get('created_at', {}).get('date', 'N/A') if asset.get('created_at') else 'N/A'}
Letztes Audit: {asset.get('last_audit_date', 'Nie')}
Maintenance erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

STANDORT & ZUWEISUNG:
===================
Standort: {asset.get('location', {}).get('name', 'N/A') if asset.get('location') else 'N/A'}
Zugewiesen an: {asset.get('assigned_to', {}).get('name', 'Nicht zugewiesen') if asset.get('assigned_to') else 'Nicht zugewiesen'}

{'DRINGENDE' if is_new else 'STANDARD'} AUDIT-AUFGABEN:
{'=' * 30}
☐ Asset physisch lokalisieren und überprüfen
☐ Zustand und Vollständigkeit dokumentieren
☐ Standort bestätigen oder korrigieren
☐ Zuweisung verifizieren
☐ {'Erstaudit' if is_new else 'Audit'} in Snipe-IT durchführen
☐ Asset-Informationen vervollständigen

Automatisch erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        return notes.strip()

def main():
    """Hauptfunktion"""
    print("Umfassende Audit-Suche - ALLE Assets")
    print("=" * 60)
    print("Findet ALLE Assets, die ein Audit benötigen (inklusive neue Assets)")
    print()
    
    # Check configuration
    if not os.getenv('SNIPE_IT_URL') or not os.getenv('SNIPE_IT_API_TOKEN'):
        print("Snipe-IT Konfiguration fehlt in integration.env")
        sys.exit(1)
    
    # Initialize finder
    finder = ComprehensiveAuditFinder(
        os.getenv('SNIPE_IT_URL'),
        os.getenv('SNIPE_IT_API_TOKEN')
    )
    
    # Finde alle Assets, die Audit benötigen
    audit_assets = finder.get_all_assets_needing_audit()
    
    if not audit_assets:
        print("Keine Assets gefunden, die ein Audit benötigen.")
        return
    
    print(f"\n{len(audit_assets)} Asset(s) benötigen Audit:")
    print()
    
    created = 0
    skipped = 0
    
    for asset in audit_assets:
        asset_tag = asset.get('asset_tag', 'Unknown')
        asset_name = asset.get('name', 'Unknown')
        created_at = asset.get('created_at', {})
        if isinstance(created_at, dict):
            created_date = created_at.get('date', '')[:10]  # Nur Datum
        else:
            created_date = str(created_at)[:10] if created_at else 'Unknown'
        
        print(f"{asset_name} ({asset_tag}) - Erstellt: {created_date}")
        
        if finder.create_audit_maintenance(asset):
            print(f"   Maintenance erstellt")
            created += 1
        else:
            print(f"   Übersprungen (bereits vorhanden)")
            skipped += 1
    
    print(f"\n" + "=" * 60)
    print(f"ERGEBNIS:")
    print(f"   Assets gefunden: {len(audit_assets)}")
    print(f"   Maintenances erstellt: {created}")
    print(f"   Übersprungen: {skipped}")
    
    if created > 0:
        print(f"\nNeue Maintenances erstellt!")
        print(f"  Öffnen Sie: {os.getenv('SNIPE_IT_URL')}/admin/maintenances")
        print(f"  Filtern Sie nach: 'Audit Required'")
        print(f"  Neue Assets sind mit 🚨 markiert")

if __name__ == "__main__":
    main()
