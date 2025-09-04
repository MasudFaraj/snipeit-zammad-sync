#!/usr/bin/env python3
"""
Sofort-Erkennung für neue Assets, die heute hinzugefügt wurden
Speziell für den neuen Asset, der vor 5 Minuten hinzugefügt wurde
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

class NewAssetDetector:
    """Spezieller Detector für neue Assets"""
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
    
    def get_all_recent_assets(self) -> List[Dict]:
        """Hole alle Assets der letzten 24 Stunden"""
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
            return data.get('rows', [])
            
        except requests.exceptions.RequestException as e:
            print(f"Error getting assets: {e}")
            return []
    
    def analyze_recent_assets(self) -> List[Dict]:
        """Analysiere Assets der letzten 24 Stunden"""
        assets = self.get_all_recent_assets()
        
        now = datetime.now()
        today = now.strftime('%Y-%m-%d')
        yesterday = (now - timedelta(days=1)).strftime('%Y-%m-%d')
        
        recent_assets = []
        today_assets = []
        
        print(f"Analysiere {len(assets)} Assets...")
        print(f"Suche nach Assets von heute ({today}) und gestern ({yesterday})")
        print()
        
        for asset in assets:
            created_at = asset.get('created_at', {})
            if isinstance(created_at, dict):
                created_date = created_at.get('date', '')
            else:
                created_date = str(created_at) if created_at else ''
            
            asset_tag = asset.get('asset_tag', 'N/A')
            asset_name = asset.get('name', 'N/A')
            asset_id = asset.get('id', 'N/A')
            last_audit = asset.get('last_audit_date', 'Nie')
            
            # Heute hinzugefügt
            if created_date.startswith(today):
                today_assets.append(asset)
                print(f"HEUTE: {asset_name} ({asset_tag}) - ID: {asset_id}")
                print(f"   Erstellt: {created_date}")
                print(f"   Letztes Audit: {last_audit}")
                print(f"   Status: {'AUDIT ERFORDERLICH' if not last_audit or last_audit == 'Nie' else '✅ Audit vorhanden'}")
                print()
                
                # Für Audit-Maintenance vormerken
                if not last_audit or last_audit == 'Nie':
                    recent_assets.append(asset)
            
            # Gestern hinzugefügt (zur Info)
            elif created_date.startswith(yesterday):
                print(f"GESTERN: {asset_name} ({asset_tag}) - ID: {asset_id}")
                print(f"   Erstellt: {created_date}")
                print(f"   Letztes Audit: {last_audit}")
                print()
        
        print(f"ZUSAMMENFASSUNG:")
        print(f"   Heute hinzugefügt: {len(today_assets)}")
        print(f"   Benötigen Audit: {len(recent_assets)}")
        
        return recent_assets
    
    def create_maintenance_for_asset(self, asset: Dict) -> bool:
        """Erstelle Maintenance für einen spezifischen Asset"""
        try:
            asset_id = asset.get('id')
            asset_tag = asset.get('asset_tag', 'Unknown')
            asset_name = asset.get('name', 'Unknown Asset')
            
            # Prüfe ob bereits Maintenance vorhanden
            if self.check_existing_maintenance(asset_id):
                print(f"    Maintenance bereits vorhanden für {asset_tag}")
                return False
            
            maintenance_data = {
                "asset_id": asset_id,
                "name": f"Sofort-Audit - {asset_name} ({asset_tag})",
                "asset_maintenance_type": "Audit Required",
                "start_date": datetime.now().strftime('%Y-%m-%d'),
                "notes": self.create_urgent_audit_notes(asset),
                "is_warranty": False
            }
            
            url = f"{self.base_url}/api/v1/maintenances"
            response = self.session.post(url, json=maintenance_data)
            
            if response.status_code in [200, 201]:
                print(f"   SOFORT-Maintenance erstellt für {asset_tag}")
                return True
            else:
                print(f"   Fehler: HTTP {response.status_code}")
                print(f"   Response: {response.text[:200]}...")
                return False
                
        except Exception as e:
            print(f"    Fehler: {e}")
            return False
    
    def check_existing_maintenance(self, asset_id: int) -> bool:
        """Prüfe ob bereits Maintenance vorhanden"""
        try:
            url = f"{self.base_url}/api/v1/maintenances"
            params = {'asset_id': asset_id, 'limit': 10}
            response = self.session.get(url, params=params)
            
            if response.status_code == 200:
                data = response.json()
                maintenances = data.get('rows', [])
                
                # Prüfe auf offene Audit-Maintenances
                for maintenance in maintenances:
                    if (maintenance.get('asset_maintenance_type') == 'Audit Required' and 
                        not maintenance.get('completion_date')):
                        return True
            
            return False
            
        except Exception as e:
            print(f"Fehler beim Prüfen der Maintenances: {e}")
            return False
    
    def create_urgent_audit_notes(self, asset: Dict) -> str:
        """Erstelle Notizen für dringenden Audit"""
        notes = f""" SOFORT-AUDIT ERFORDERLICH

Dieses Asset wurde heute hinzugefügt und benötigt ein sofortiges Audit!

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
Erstellt am: {asset.get('created_at', {}).get('date', 'N/A') if asset.get('created_at') else 'N/A'}
Letztes Audit: {asset.get('last_audit_date', 'Nie')}
Maintenance erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

STANDORT & ZUWEISUNG:
===================
Standort: {asset.get('location', {}).get('name', 'N/A') if asset.get('location') else 'N/A'}
Zugewiesen an: {asset.get('assigned_to', {}).get('name', 'Nicht zugewiesen') if asset.get('assigned_to') else 'Nicht zugewiesen'}

DRINGENDE AUDIT-AUFGABEN:
===========================
☐ Asset physisch lokalisieren und überprüfen
☐ Zustand und Vollständigkeit dokumentieren
☐ Standort bestätigen oder korrigieren
☐ Zuweisung verifizieren
☐ Erstaudit in Snipe-IT durchführen
☐ Asset-Informationen vervollständigen

⚡ PRIORITÄT: HOCH - Neues Asset benötigt sofortige Überprüfung!

Automatisch erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        return notes.strip()

def main():
    """Hauptfunktion für Sofort-Erkennung"""
    print("Sofort-Erkennung für neue Assets")
    print("=" * 60)
    print("Sucht nach Assets, die heute hinzugefügt wurden und sofort geprüft werden müssen.")
    print()
    
    # Check configuration
    if not os.getenv('SNIPE_IT_URL') or not os.getenv('SNIPE_IT_API_TOKEN'):
        print("Snipe-IT Konfiguration fehlt in integration.env")
        sys.exit(1)
    
    # Initialize detector
    detector = NewAssetDetector(
        os.getenv('SNIPE_IT_URL'),
        os.getenv('SNIPE_IT_API_TOKEN')
    )
    
    # Analysiere neue Assets
    new_assets = detector.analyze_recent_assets()
    
    if not new_assets:
        print("\n Keine neuen Assets gefunden, die ein Audit benötigen.")
        return
    
    print(f"\n {len(new_assets)} neue Asset(s) benötigen sofortiges Audit!")
    print("\nErstelle Sofort-Maintenances...")
    
    created = 0
    for asset in new_assets:
        asset_tag = asset.get('asset_tag', 'Unknown')
        asset_name = asset.get('name', 'Unknown')
        
        print(f"\n{asset_name} ({asset_tag})")
        if detector.create_maintenance_for_asset(asset):
            created += 1
    
    print(f"\n" + "=" * 60)
    print(f"ERGEBNIS:")
    print(f"   Neue Assets gefunden: {len(new_assets)}")
    print(f"   Sofort-Maintenances erstellt: {created}")
    
    if created > 0:
        print(f"\nSOFORTIGE AKTION ERFORDERLICH!")
        print(f"  Öffnen Sie: {os.getenv('SNIPE_IT_URL')}/admin/maintenances")
        print(f"  Filtern Sie nach: 'Audit Required'")
        print(f"  Priorisieren Sie: 'Sofort-Audit' Einträge")

if __name__ == "__main__":
    main()
