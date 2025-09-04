#!/usr/bin/env python3
"""
Konfiguriert Assets für das Snipe-IT Audit-System
Setzt next_audit_date für Assets, damit sie in "Due for Audit" erscheinen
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

class AuditDateConfigurator:
    """Konfiguriert Audit-Daten für Assets"""
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
    
    def get_assets_without_audit_date(self) -> List[Dict]:
        """Hole Assets ohne next_audit_date"""
        try:
            url = f"{self.base_url}/api/v1/hardware"
            params = {
                'limit': 100,  # Weniger Assets um API-Limit zu vermeiden
                'sort': 'created_at',
                'order': 'desc'
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            assets_without_audit = []
            
            for asset in data.get('rows', []):
                next_audit_date = asset.get('next_audit_date')
                last_audit_date = asset.get('last_audit_date')
                
                # Asset hat kein Audit-Datum oder ist überfällig
                if not next_audit_date or next_audit_date == 'Nie' or not last_audit_date:
                    assets_without_audit.append(asset)
            
            return assets_without_audit
            
        except requests.exceptions.RequestException as e:
            print(f"Error getting assets: {e}")
            return []
    
    def set_audit_date_for_asset(self, asset: Dict, days_from_now: int = 0) -> bool:
        """Setzt Audit-Datum für einen Asset"""
        try:
            asset_id = asset.get('id')
            asset_tag = asset.get('asset_tag', 'Unknown')
            
            # Berechne Audit-Datum
            if days_from_now <= 0:
                # Sofort fällig (gestern)
                audit_date = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
                priority = "SOFORT"
            else:
                # In X Tagen fällig
                audit_date = (datetime.now() + timedelta(days=days_from_now)).strftime('%Y-%m-%d')
                priority = f"in {days_from_now} Tagen"
            
            # Asset-Update-Daten
            update_data = {
                "next_audit_date": audit_date
            }
            
            url = f"{self.base_url}/api/v1/hardware/{asset_id}"
            response = self.session.patch(url, json=update_data)
            
            if response.status_code in [200, 201]:
                print(f"   ✅ {asset_tag}: Audit-Datum gesetzt ({priority})")
                return True
            else:
                print(f"   ❌ {asset_tag}: Fehler HTTP {response.status_code}")
                if response.status_code == 429:
                    print(f"      API-Limit erreicht - Pause erforderlich")
                return False
                
        except Exception as e:
            print(f"   ❌ {asset.get('asset_tag', 'Unknown')}: {e}")
            return False
    
    def check_due_for_audit_api(self) -> List[Dict]:
        """Prüfe aktuelle "Due for Audit" Assets"""
        try:
            url = f"{self.base_url}/api/v1/hardware/audit/due-or-overdue"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success' or 'total' in data or 'rows' in data:
                return data.get('rows', [])
            return []
                
        except requests.exceptions.RequestException as e:
            print(f"Error checking due for audit: {e}")
            return []

def main():
    """Hauptfunktion"""
    print("🔧 Snipe-IT Audit-Datum Konfigurator")
    print("=" * 60)
    print("Konfiguriert Assets, damit sie in 'Due for Audit' erscheinen")
    print()
    
    # Check configuration
    if not os.getenv('SNIPE_IT_URL') or not os.getenv('SNIPE_IT_API_TOKEN'):
        print("❌ Snipe-IT Konfiguration fehlt in integration.env")
        sys.exit(1)
    
    # Initialize configurator
    configurator = AuditDateConfigurator(
        os.getenv('SNIPE_IT_URL'),
        os.getenv('SNIPE_IT_API_TOKEN')
    )
    
    # Prüfe aktuelle "Due for Audit" Assets
    print("🔍 Prüfe aktuelle 'Due for Audit' Assets...")
    current_due = configurator.check_due_for_audit_api()
    print(f"   📋 {len(current_due)} Assets aktuell in 'Due for Audit'")
    
    # Hole Assets ohne Audit-Datum
    print("\n🔍 Suche Assets ohne Audit-Datum...")
    assets_without_audit = configurator.get_assets_without_audit_date()
    
    if not assets_without_audit:
        print("✅ Alle Assets haben bereits Audit-Daten konfiguriert.")
        return
    
    print(f"📋 {len(assets_without_audit)} Asset(s) ohne Audit-Datum gefunden:")
    print()
    
    # Interaktive Konfiguration
    print("🎯 KONFIGURATIONSOPTIONEN:")
    print("1. Alle Assets SOFORT fällig machen (erscheinen in 'Due for Audit')")
    print("2. Neue Assets (heute erstellt) SOFORT fällig machen")
    print("3. Alle Assets in 7 Tagen fällig machen")
    print("4. Nur die ersten 10 Assets konfigurieren (API-Limit vermeiden)")
    print("5. Abbrechen")
    
    choice = input("\nWählen Sie eine Option (1-5): ").strip()
    
    if choice == "5":
        print("Abgebrochen.")
        return
    
    # Bestimme Konfiguration
    if choice == "1":
        days_offset = 0  # Sofort fällig
        assets_to_configure = assets_without_audit
        description = "ALLE Assets sofort fällig"
    elif choice == "2":
        days_offset = 0  # Sofort fällig
        today = datetime.now().strftime('%Y-%m-%d')
        assets_to_configure = [
            asset for asset in assets_without_audit 
            if asset.get('created_at', {}).get('date', '').startswith(today)
        ]
        description = "Nur heute erstellte Assets sofort fällig"
    elif choice == "3":
        days_offset = 7  # In 7 Tagen fällig
        assets_to_configure = assets_without_audit
        description = "ALLE Assets in 7 Tagen fällig"
    elif choice == "4":
        days_offset = 0  # Sofort fällig
        assets_to_configure = assets_without_audit[:10]  # Nur erste 10
        description = "Erste 10 Assets sofort fällig"
    else:
        print("Ungültige Auswahl.")
        return
    
    if not assets_to_configure:
        print(f"❌ Keine Assets für '{description}' gefunden.")
        return
    
    print(f"\n🚀 Konfiguriere {len(assets_to_configure)} Assets: {description}")
    print()
    
    configured = 0
    failed = 0
    
    for i, asset in enumerate(assets_to_configure, 1):
        asset_tag = asset.get('asset_tag', 'Unknown')
        asset_name = asset.get('name', 'Unknown')
        
        print(f"📦 {i}/{len(assets_to_configure)}: {asset_name} ({asset_tag})")
        
        if configurator.set_audit_date_for_asset(asset, days_offset):
            configured += 1
        else:
            failed += 1
            
        # Pause bei API-Limit
        if (i % 10 == 0) and (i < len(assets_to_configure)):
            print(f"   ⏸️  Kurze Pause nach {i} Assets...")
            import time
            time.sleep(2)
    
    print(f"\n" + "=" * 60)
    print(f"📊 ERGEBNIS:")
    print(f"   Assets konfiguriert: {configured}")
    print(f"   Fehlgeschlagen: {failed}")
    
    if configured > 0:
        print(f"\n🎉 Erfolgreich konfiguriert!")
        print(f"📋 Prüfen Sie jetzt: {os.getenv('SNIPE_IT_URL')}/admin/hardware/audit/due")
        print(f"🔍 Oder gehen Sie zu: Reports → Audit Report")
        print(f"⚡ Die konfigurierten Assets sollten jetzt in 'Due for Audit' erscheinen!")
        
        # Nochmal prüfen
        print(f"\n🔍 Prüfe 'Due for Audit' nach Konfiguration...")
        new_due = configurator.check_due_for_audit_api()
        print(f"   📋 {len(new_due)} Assets jetzt in 'Due for Audit' (+{len(new_due) - len(current_due)} neue)")

if __name__ == "__main__":
    main()
