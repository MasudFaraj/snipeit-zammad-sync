#!/usr/bin/env python3
"""
E-Mail-basierte Alternative zur Zammad-Integration
Sendet E-Mails für fällige Audits statt Zammad-Tickets zu erstellen
"""

import os
import sys
import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from typing import List, Dict
from dotenv import load_dotenv

# Load environment variables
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
            url = f"{self.base_url}/api/v1/hardware/audit/due-or-overdue"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success' or 'total' in data or 'rows' in data:
                return data.get('rows', [])
            else:
                print(f"Error from Snipe-IT API: {data.get('messages', 'Unknown error')}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to Snipe-IT: {e}")
            return []

def create_email_body(assets: List[Dict]) -> str:
    """Create email body with all assets due for audit"""
    
    body = f"""Hallo,

das Snipe-IT Audit-System hat {len(assets)} Asset(s) gefunden, die für ein Audit fällig sind:

"""
    
    for i, asset in enumerate(assets, 1):
        body += f"""
{i}. ASSET: {asset.get('name', 'Unknown')} ({asset.get('asset_tag', 'N/A')})
   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   Modell: {asset.get('model', {}).get('name', 'N/A') if asset.get('model') else 'N/A'}
   Seriennummer: {asset.get('serial', 'N/A')}
   Standort: {asset.get('location', {}).get('name', 'N/A') if asset.get('location') else 'N/A'}
   Zugewiesen an: {asset.get('assigned_to', {}).get('name', 'Nicht zugewiesen') if asset.get('assigned_to') else 'Nicht zugewiesen'}
   Letztes Audit: {asset.get('last_audit_date', 'Nie')}
   Nächstes Audit fällig: {asset.get('next_audit_date', 'N/A')}
   
   Link: {os.getenv('SNIPE_IT_URL', 'http://localhost:8080')}/hardware/{asset.get('id', '')}
"""
    
    body += f"""

NÄCHSTE SCHRITTE:
================
☐ Assets physisch überprüfen
☐ Zustand dokumentieren  
☐ Standort bestätigen
☐ Audits in Snipe-IT durchführen

Diese E-Mail wurde automatisch vom Snipe-IT Audit-System erstellt.
Zeitpunkt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Mit freundlichen Grüßen,
Ihr Snipe-IT Audit-System
"""
    
    return body

def send_email(subject: str, body: str, to_email: str) -> bool:
    """Send email notification"""
    try:
        # E-Mail-Konfiguration (anpassen nach Bedarf)
        smtp_server = "smtp.gmail.com"  # Oder Ihr SMTP-Server
        smtp_port = 587
        from_email = os.getenv('SYSTEM_EMAIL', 'system@company.com')
        from_password = "your_email_password"  # Oder App-Passwort
        
        # E-Mail erstellen
        msg = MIMEMultipart()
        msg['From'] = from_email
        msg['To'] = to_email
        msg['Subject'] = subject
        
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # SMTP-Verbindung (auskommentiert für Sicherheit)
        # server = smtplib.SMTP(smtp_server, smtp_port)
        # server.starttls()
        # server.login(from_email, from_password)
        # text = msg.as_string()
        # server.sendmail(from_email, to_email, text)
        # server.quit()
        
        # Für Demo: E-Mail in Datei speichern
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"emails/audit_notification_{timestamp}.txt"
        
        os.makedirs('emails', exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"To: {to_email}\n")
            f.write(f"Subject: {subject}\n")
            f.write(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")
            f.write(body)
        
        print(f"E-Mail gespeichert: {filename}")
        print(f"   (SMTP auskommentiert - konfigurieren Sie Ihre E-Mail-Einstellungen)")
        
        return True
        
    except Exception as e:
        print(f"E-Mail-Fehler: {e}")
        return False

def main():
    """Main function for email-based integration"""
    print("Snipe-IT E-Mail Audit-Benachrichtigung")
    print("=" * 60)
    
    # Check Snipe-IT configuration
    if not os.getenv('SNIPE_IT_URL') or not os.getenv('SNIPE_IT_API_TOKEN'):
        print("Snipe-IT Konfiguration fehlt in integration.env")
        sys.exit(1)
    
    # Initialize Snipe-IT client
    snipe_client = SnipeITClient(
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
    
    for asset in assets_due:
        print(f"   {asset.get('name', 'Unknown')} ({asset.get('asset_tag', 'N/A')})")
    
    # Create and send email
    subject = f"Snipe-IT Audit-Benachrichtigung - {len(assets_due)} Asset(s) fällig"
    body = create_email_body(assets_due)
    to_email = os.getenv('SYSTEM_EMAIL', 'admin@company.com')
    
    print(f"\nSende Benachrichtigung an: {to_email}")
    
    if send_email(subject, body, to_email):
        print("E-Mail-Benachrichtigung erfolgreich!")
    else:
        print("E-Mail-Versand fehlgeschlagen")
    
    print(f"\nZUSAMMENFASSUNG:")
    print(f"   Assets gefunden: {len(assets_due)}")
    print(f"   E-Mail erstellt: ✅")
    print(f"   Gespeichert in: emails/ Ordner")

if __name__ == "__main__":
    main()
