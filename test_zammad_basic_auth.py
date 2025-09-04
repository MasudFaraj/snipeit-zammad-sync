#!/usr/bin/env python3
"""
Test Zammad mit HTTP Basic Authentication als Alternative
"""

import os
import requests
import base64
from dotenv import load_dotenv

load_dotenv('integration.env')

def test_basic_auth():
    """Teste HTTP Basic Authentication"""
    zammad_url = os.getenv('ZAMMAD_URL')
    
    print("Zammad HTTP Basic Auth Test")
    print("=" * 50)
    print("Falls Token nicht funktioniert, können wir Basic Auth verwenden.")
    print()
    
    # Benutzerdaten abfragen
    email = input("Zammad E-Mail: ").strip()
    password = input("Zammad Passwort: ").strip()
    
    if not email or not password:
        print("E-Mail und Passwort sind erforderlich!")
        return False
    
    # Basic Auth Header erstellen
    credentials = f"{email}:{password}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    
    headers = {
        'Authorization': f'Basic {encoded_credentials}',
        'Content-Type': 'application/json'
    }
    
    try:
        # Test mit /api/v1/users/me
        url = f"{zammad_url}/api/v1/users/me"
        response = requests.get(url, headers=headers, timeout=10)
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            print("Basic Auth funktioniert!")
            
            try:
                data = response.json()
                print(f"Angemeldet als: {data.get('firstname', '')} {data.get('lastname', '')}")
                
                # integration.env mit Basic Auth aktualisieren
                update_env = input("\nSoll integration.env mit Basic Auth aktualisiert werden? (j/n): ").lower()
                if update_env == 'j':
                    update_integration_env_basic_auth(email, password)
                
                return True
            except Exception as e:
                print(f"JSON Parse Error: {e}")
                return True
        else:
            print(f"Basic Auth fehlgeschlagen: {response.text[:100]}...")
            return False
            
    except Exception as e:
        print(f"Request Error: {e}")
        return False

def update_integration_env_basic_auth(email, password):
    """Aktualisiere integration.env für Basic Auth"""
    try:
        # Aktuelle Datei lesen
        with open('integration.env', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Basic Auth Zeilen hinzufügen/ersetzen
        lines = content.split('\n')
        
        # Entferne alte Token-Zeile und füge Basic Auth hinzu
        new_lines = []
        for line in lines:
            if line.startswith('ZAMMAD_API_TOKEN='):
                new_lines.append(f'# ZAMMAD_API_TOKEN={line.split("=", 1)[1]} # Token funktioniert nicht')
                new_lines.append(f'ZAMMAD_EMAIL={email}')
                new_lines.append(f'ZAMMAD_PASSWORD={password}')
            else:
                new_lines.append(line)
        
        # Datei schreiben
        with open('integration.env', 'w', encoding='utf-8') as f:
            f.write('\n'.join(new_lines))
        
        print("integration.env mit Basic Auth aktualisiert!")
        print("Das Integrationsskript muss angepasst werden, um Basic Auth zu verwenden.")
        
    except Exception as e:
        print(f"Fehler beim Aktualisieren: {e}")

if __name__ == "__main__":
    test_basic_auth()
