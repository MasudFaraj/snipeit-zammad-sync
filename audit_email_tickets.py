#!/usr/bin/env python3
"""
E-Mail-basierte Ticket-Erstellung für fällige Audits
Sendet E-Mails für jeden fälligen Asset oder erstellt eine Zusammenfassung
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

class AuditEmailTickets:
    """E-Mail-basierte Ticket-Erstellung"""
    
    def __init__(self, snipe_url: str, snipe_token: str):
        self.snipe_url = snipe_url.rstrip('/')
        self.snipe_token = snipe_token
        
        # Snipe-IT Session
        self.snipe_session = requests.Session()
        self.snipe_session.headers.update({
            'Authorization': f'Bearer {self.snipe_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
    
    def get_due_for_audit_assets(self) -> List[Dict]:
        """Hole alle Assets, die für Audit fällig sind"""
        try:
            url = f"{self.snipe_url}/api/v1/hardware/audit/due-or-overdue"
            response = self.snipe_session.get(url)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success' or 'total' in data or 'rows' in data:
                assets = data.get('rows', [])
                print(f"{len(assets)} Assets für Audit fällig gefunden")
                return assets
            else:
                print(f"Snipe-IT API Fehler: {data.get('messages', 'Unknown error')}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"Snipe-IT Verbindungsfehler: {e}")
            return []
    
    def create_individual_email_tickets(self, assets: List[Dict]):
        """Erstelle individuelle E-Mail-Tickets für jeden Asset"""
        print(f"Erstelle individuelle E-Mail-Tickets für {len(assets)} Assets...")
        
        os.makedirs('email_tickets', exist_ok=True)
        
        for i, asset in enumerate(assets, 1):
            asset_tag = asset.get('asset_tag', 'Unknown')
            asset_name = asset.get('name', 'Unknown Asset')
            
            print(f"{i}/{len(assets)}: {asset_name} ({asset_tag})")
            
            # E-Mail-Inhalt erstellen
            subject = f"[AUDIT FÄLLIG] {asset_name} ({asset_tag})"
            body = self.create_individual_email_body(asset)
            
            # E-Mail-Datei speichern
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            safe_tag = asset_tag.replace('/', '_').replace('\\', '_')
            filename = f"email_tickets/audit_{safe_tag}_{timestamp}.eml"
            
            self.save_email_file(filename, subject, body)
            print(f"   E-Mail-Ticket gespeichert: {filename}")
    
    def create_summary_email_ticket(self, assets: List[Dict]):
        """Erstelle eine Zusammenfassungs-E-Mail mit allen fälligen Assets"""
        print(f"Erstelle Zusammenfassungs-E-Mail für {len(assets)} Assets...")
        
        os.makedirs('email_tickets', exist_ok=True)
        
        subject = f"[AUDIT REPORT] {len(assets)} Assets für Audit fällig"
        body = self.create_summary_email_body(assets)
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"email_tickets/audit_summary_{timestamp}.eml"
        
        self.save_email_file(filename, subject, body)
        print(f"Zusammenfassungs-E-Mail gespeichert: {filename}")
    
    def create_individual_email_body(self, asset: Dict) -> str:
        """Erstelle E-Mail-Inhalt für einzelnen Asset"""
        assigned_to = asset.get('assigned_to', {}) or {}
        location = asset.get('location', {}) or {}
        model = asset.get('model', {}) or {}
        status_label = asset.get('status_label', {}) or {}
        
        body = f"""Hallo,

ein Asset ist für ein Audit fällig und muss überprüft werden.

ASSET-INFORMATIONEN:
==================
Asset-Tag: {asset.get('asset_tag', 'N/A')}
Name: {asset.get('name', 'N/A')}
ID: {asset.get('id', 'N/A')}
Modell: {model.get('name', 'N/A')}
Seriennummer: {asset.get('serial', 'N/A')}
Status: {status_label.get('name', 'N/A')}

STANDORT & ZUWEISUNG:
===================
Standort: {location.get('name', 'N/A')}
Zugewiesen an: {assigned_to.get('name', 'Nicht zugewiesen')}
Abteilung: {assigned_to.get('department', {}).get('name', 'N/A') if assigned_to.get('department') else 'N/A'}

AUDIT-INFORMATIONEN:
==================
Letztes Audit: {asset.get('last_audit_date', 'Nie')}
Nächstes Audit fällig: {asset.get('next_audit_date', 'N/A')}
Überfällig seit: {self.calculate_overdue_days(asset.get('next_audit_date'))}

AKTIONEN:
========
☐ Asset physisch überprüfen
☐ Zustand dokumentieren
☐ Standort bestätigen
☐ Zuweisung verifizieren
☐ Audit in Snipe-IT durchführen

LINKS:
=====
Asset anzeigen: {self.snipe_url}/hardware/{asset.get('id', '')}
Audit durchführen: {self.snipe_url}/hardware/{asset.get('id', '')}/audit

Mit freundlichen Grüßen,
Ihr Snipe-IT Audit-System

Automatisch erstellt am: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        return body.strip()
    
    def create_summary_email_body(self, assets: List[Dict]) -> str:
        """Erstelle Zusammenfassungs-E-Mail mit allen Assets"""
        body = f"""Hallo,

das Snipe-IT Audit-System hat {len(assets)} Asset(s) gefunden, die für ein Audit fällig sind.

ZUSAMMENFASSUNG:
==============
Anzahl fälliger Assets: {len(assets)}
Bericht erstellt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

FÄLLIGE ASSETS:
=============
"""
        
        for i, asset in enumerate(assets, 1):
            assigned_to = asset.get('assigned_to', {}) or {}
            location = asset.get('location', {}) or {}
            
            body += f"""
{i}. {asset.get('name', 'Unknown')} ({asset.get('asset_tag', 'N/A')})
   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   Standort: {location.get('name', 'N/A')}
   Zugewiesen an: {assigned_to.get('name', 'Nicht zugewiesen')}
   Letztes Audit: {asset.get('last_audit_date', 'Nie')}
   Überfällig seit: {self.calculate_overdue_days(asset.get('next_audit_date'))}
   Link: {self.snipe_url}/hardware/{asset.get('id', '')}
"""
        
        body += f"""

NÄCHSTE SCHRITTE:
===============
1. Öffnen Sie Snipe-IT: {self.snipe_url}/admin/hardware/audit/due
2. Arbeiten Sie die fälligen Audits systematisch ab
3. Führen Sie für jeden Asset das Audit durch
4. Markieren Sie abgeschlossene Audits in Snipe-IT

AUDIT-WORKFLOW:
=============
☐ Asset physisch lokalisieren
☐ Zustand und Vollständigkeit prüfen
☐ Standort bestätigen
☐ Zuweisung verifizieren
☐ Audit in Snipe-IT durchführen

Mit freundlichen Grüßen,
Ihr Snipe-IT Audit-System

Automatisch erstellt am: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""
        return body.strip()
    
    def calculate_overdue_days(self, next_audit_date: str) -> str:
        """Berechne wie viele Tage das Audit überfällig ist"""
        if not next_audit_date or next_audit_date == 'N/A':
            return "Unbekannt"
        
        try:
            audit_date = datetime.strptime(next_audit_date, '%Y-%m-%d').date()
            today = date.today()
            overdue_days = (today - audit_date).days
            
            if overdue_days > 0:
                return f"{overdue_days} Tag(e)"
            else:
                return "Nicht überfällig"
        except:
            return "Unbekannt"
    
    def save_email_file(self, filename: str, subject: str, body: str):
        """Speichere E-Mail als .eml Datei"""
        try:
            email_content = f"""From: {os.getenv('SYSTEM_EMAIL', 'audit@company.com')}
To: {os.getenv('SYSTEM_EMAIL', 'admin@company.com')}
Subject: {subject}
Date: {datetime.now().strftime('%a, %d %b %Y %H:%M:%S +0000')}
Content-Type: text/plain; charset=utf-8

{body}
"""
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(email_content)
                
        except Exception as e:
            print(f"   Fehler beim Speichern: {e}")

def main():
    """Hauptfunktion"""
    print("Audit E-Mail Tickets Generator")
    print("=" * 60)
    print("Erstellt E-Mail-Tickets für alle Assets, die für Audit fällig sind")
    print()
    
    # Check configuration
    if not os.getenv('SNIPE_IT_URL') or not os.getenv('SNIPE_IT_API_TOKEN'):
        print("Snipe-IT Konfiguration fehlt in integration.env")
        sys.exit(1)
    
    # Initialize client
    client = AuditEmailTickets(
        os.getenv('SNIPE_IT_URL'),
        os.getenv('SNIPE_IT_API_TOKEN')
    )
    
    # Hole fällige Assets
    due_assets = client.get_due_for_audit_assets()
    
    if not due_assets:
        print("Keine Assets für Audit fällig gefunden.")
        return
    
    print(f"{len(due_assets)} Asset(s) für Audit fällig")
    print()
    
    # Optionen anzeigen
    print("E-MAIL-TICKET OPTIONEN:")
    print("1. Individuelle E-Mails für jeden Asset (empfohlen für wenige Assets)")
    print("2. Eine Zusammenfassungs-E-Mail mit allen Assets (empfohlen für viele Assets)")
    print("3. Beide Varianten erstellen")
    print("4. Abbrechen")
    
    choice = input(f"\nWählen Sie eine Option (1-4): ").strip()
    
    if choice == "4":
        print("Abgebrochen.")
        return
    elif choice == "1":
        client.create_individual_email_tickets(due_assets)
    elif choice == "2":
        client.create_summary_email_ticket(due_assets)
    elif choice == "3":
        client.create_individual_email_tickets(due_assets)
        print()
        client.create_summary_email_ticket(due_assets)
    else:
        print("Ungültige Auswahl.")
        return
    
    print(f"\n" + "=" * 60)
    print(f"ERGEBNIS:")
    print(f"   Assets verarbeitet: {len(due_assets)}")
    print(f"   E-Mail-Tickets erstellt: ✅")
    print(f"   Gespeichert in: email_tickets/ Ordner")
    
    print(f"\nNÄCHSTE SCHRITTE:")
    print(f"1. Öffnen Sie den 'email_tickets/' Ordner")
    print(f"2. Öffnen Sie die .eml Dateien mit Ihrem E-Mail-Client")
    print(f"3. Senden Sie die E-Mails an die zuständigen Personen")
    print(f"4. Oder importieren Sie sie in Ihr Ticket-System")
    
    print(f"\nTIPP:")
    print(f"Die .eml Dateien können direkt in Outlook, Thunderbird oder")
    print(f"andere E-Mail-Clients importiert werden!")

if __name__ == "__main__":
    main()
