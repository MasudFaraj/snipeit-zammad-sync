#!/usr/bin/env python3
"""
Detaillierter Debug-Test für API-Verbindungen
Zeigt genau an, was bei den API-Aufrufen schiefgeht
"""

import os
import sys
import json
import requests
from dotenv import load_dotenv

# Load environment variables from integration.env file
load_dotenv('integration.env')

def debug_snipe_it_api():
    """Detaillierter Test der Snipe-IT API"""
    print("Detaillierter Snipe-IT API Test")
    print("=" * 50)
    
    snipe_url = os.getenv('SNIPE_IT_URL')
    api_token = os.getenv('SNIPE_IT_API_TOKEN')
    
    print(f"URL: {snipe_url}")
    print(f"Token (erste 20 Zeichen): {api_token[:20]}...")
    print()
    
    # Test 1: Basis-Verbindung
    print("1. Teste Basis-Verbindung...")
    try:
        response = requests.get(snipe_url, timeout=10)
        print(f"   Basis-URL erreichbar: HTTP {response.status_code}")
    except Exception as e:
        print(f"   Basis-URL nicht erreichbar: {e}")
        return False
    
    # Test 2: API-Endpunkt ohne Token
    print("\n2. Teste API-Endpunkt ohne Token...")
    try:
        api_url = f"{snipe_url}/api/v1/hardware"
        response = requests.get(api_url, timeout=10)
        print(f"   Status Code: {response.status_code}")
        print(f"   Response: {response.text[:200]}...")
    except Exception as e:
        print(f"   API-Endpunkt Fehler: {e}")
    
    # Test 3: API-Endpunkt mit Token
    print("\n3. Teste API-Endpunkt mit Token...")
    try:
        headers = {
            'Authorization': f'Bearer {api_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        
        api_url = f"{snipe_url}/api/v1/hardware"
        response = requests.get(api_url, headers=headers, timeout=10, params={'limit': 1})
        
        print(f"   Status Code: {response.status_code}")
        print(f"   Headers gesendet: {headers}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"   JSON Response erhalten")
                print(f"   Status: {data.get('status', 'Unbekannt')}")
                print(f"   Total: {data.get('total', 'Unbekannt')}")
                if data.get('status') == 'success':
                    return True
                else:
                    print(f"   API Status nicht 'success': {data.get('messages', 'Keine Nachricht')}")
            except json.JSONDecodeError:
                print(f"   Ungültige JSON Response: {response.text[:200]}...")
        else:
            print(f"   HTTP Fehler: {response.text[:200]}...")
            
    except Exception as e:
        print(f"   Token-Test Fehler: {e}")
    
    return False

def debug_zammad_api():
    """Detaillierter Test der Zammad API"""
    print("\nDetaillierter Zammad API Test")
    print("=" * 50)
    
    zammad_url = os.getenv('ZAMMAD_URL')
    api_token = os.getenv('ZAMMAD_API_TOKEN')
    
    print(f"URL: {zammad_url}")
    print(f"Token (erste 20 Zeichen): {api_token[:20]}...")
    print()
    
    # Test 1: Basis-Verbindung
    print("1. Teste Basis-Verbindung...")
    try:
        response = requests.get(zammad_url, timeout=10)
        print(f"   Basis-URL erreichbar: HTTP {response.status_code}")
    except Exception as e:
        print(f"   Basis-URL nicht erreichbar: {e}")
        return False
    
    # Test 2: API-Endpunkt ohne Token
    print("\n2. Teste API-Endpunkt ohne Token...")
    try:
        api_url = f"{zammad_url}/api/v1/tickets"
        response = requests.get(api_url, timeout=10)
        print(f"   Status Code: {response.status_code}")
        print(f"   Response: {response.text[:200]}...")
    except Exception as e:
        print(f"   API-Endpunkt Fehler: {e}")
    
    # Test 3: API-Endpunkt mit Token (Bearer)
    print("\n3. Teste API-Endpunkt mit Bearer Token...")
    try:
        headers = {
            'Authorization': f'Bearer {api_token}',
            'Content-Type': 'application/json'
        }
        
        api_url = f"{zammad_url}/api/v1/tickets"
        response = requests.get(api_url, headers=headers, timeout=10, params={'per_page': 1})
        
        print(f"   Status Code: {response.status_code}")
        print(f"   Headers gesendet: {headers}")
        
        if response.status_code == 200:
            print(f"   Bearer Token funktioniert!")
            return True
        else:
            print(f"   Bearer Token Fehler: {response.text[:200]}...")
            
    except Exception as e:
        print(f"   Bearer Token Test Fehler: {e}")
    
    # Test 4: API-Endpunkt mit Token (Token)
    print("\n4. Teste API-Endpunkt mit Token Header...")
    try:
        headers = {
            'Authorization': f'Token token={api_token}',
            'Content-Type': 'application/json'
        }
        
        api_url = f"{zammad_url}/api/v1/tickets"
        response = requests.get(api_url, headers=headers, timeout=10, params={'per_page': 1})
        
        print(f"   Status Code: {response.status_code}")
        print(f"   Headers gesendet: {headers}")
        
        if response.status_code == 200:
            print(f"   Token Header funktioniert!")
            return True
        else:
            print(f"   Token Header Fehler: {response.text[:200]}...")
            
    except Exception as e:
        print(f"   Token Header Test Fehler: {e}")
    
    return False

def main():
    """Hauptfunktion für Debug-Tests"""
    print("API Debug Test - Detaillierte Diagnose")
    print("=" * 60)
    
    # Check if integration.env exists
    if not os.path.exists('integration.env'):
        print("integration.env file not found!")
        sys.exit(1)
    
    # Test APIs
    snipe_ok = debug_snipe_it_api()
    zammad_ok = debug_zammad_api()
    
    print("\n" + "=" * 60)
    print("ZUSAMMENFASSUNG:")
    print(f"   Snipe-IT API: {'OK' if snipe_ok else 'FEHLER'}")
    print(f"   Zammad API:   {'OK' if zammad_ok else 'FEHLER'}")
    
    if snipe_ok and zammad_ok:
        print("\nAlle Tests erfolgreich! Integration kann gestartet werden.")
    else:
        print("\nNÄCHSTE SCHRITTE:")
        
        if not snipe_ok:
            print("\nSnipe-IT Probleme beheben:")
            print("1. Prüfen Sie, ob Snipe-IT wirklich auf http://localhost:8080 läuft")
            print("2. Öffnen Sie http://localhost:8080 im Browser")
            print("3. Gehen Sie zu Admin → API und erstellen Sie einen neuen Token")
            print("4. Kopieren Sie den KOMPLETTEN Token (sehr lang!)")
            print("5. Ersetzen Sie SNIPE_IT_API_TOKEN in integration.env")
            
        if not zammad_ok:
            print("\nZammad Probleme beheben:")
            print("1. Prüfen Sie, ob Zammad wirklich auf http://localhost:8081 läuft")
            print("2. Öffnen Sie http://localhost:8081 im Browser")
            print("3. Gehen Sie zu Profil → Token Access")
            print("4. Erstellen Sie einen neuen Token")
            print("5. Kopieren Sie den Token und ersetzen Sie ZAMMAD_API_TOKEN in integration.env")

if __name__ == "__main__":
    main()
