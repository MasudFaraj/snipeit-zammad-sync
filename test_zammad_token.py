#!/usr/bin/env python3
"""
Detaillierter Test für Zammad Token-Authentifizierung
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv('integration.env')

def test_zammad_token_formats():
    """Teste verschiedene Zammad Token-Formate"""
    zammad_url = os.getenv('ZAMMAD_URL')
    api_token = os.getenv('ZAMMAD_API_TOKEN')
    
    print(f"🎫 Zammad Token Test")
    print(f"URL: {zammad_url}")
    print(f"Token: {api_token}")
    print("=" * 50)
    
    # Test verschiedene Authentifizierungs-Methoden
    auth_methods = [
        ("Token token=", f'Token token={api_token}'),
        ("Bearer", f'Bearer {api_token}'),
        ("Basic", f'Basic {api_token}'),
    ]
    
    for method_name, auth_header in auth_methods:
        print(f"\n🔧 Teste {method_name} Authentifizierung...")
        
        headers = {
            'Authorization': auth_header,
            'Content-Type': 'application/json'
        }
        
        try:
            # Test mit /api/v1/users/me (eigenes Profil)
            url = f"{zammad_url}/api/v1/users/me"
            response = requests.get(url, headers=headers, timeout=10)
            
            print(f"   Status Code: {response.status_code}")
            
            if response.status_code == 200:
                print(f"    {method_name} funktioniert!")
                try:
                    data = response.json()
                    print(f"   User: {data.get('firstname', '')} {data.get('lastname', '')}")
                    return True
                except:
                    print(f"    Authentifizierung OK (JSON Parse Error)")
                    return True
            else:
                print(f"    Fehler: {response.text[:100]}...")
                
        except Exception as e:
            print(f"   Request Error: {e}")
    
    # Test mit /api/v1/groups (einfacher Endpunkt)
    print(f"\nTeste /api/v1/groups Endpunkt...")
    
    headers = {
        'Authorization': f'Token token={api_token}',
        'Content-Type': 'application/json'
    }
    
    try:
        url = f"{zammad_url}/api/v1/groups"
        response = requests.get(url, headers=headers, timeout=10)
        
        print(f"   Status Code: {response.status_code}")
        print(f"   Response: {response.text[:200]}...")
        
        if response.status_code == 200:
            print(f"   Groups Endpunkt funktioniert!")
            return True
            
    except Exception as e:
        print(f"   Groups Test Error: {e}")
    
    return False

def check_zammad_version():
    """Prüfe Zammad Version"""
    zammad_url = os.getenv('ZAMMAD_URL')
    
    print(f"\nPrüfe Zammad Version...")
    
    try:
        # Ohne Authentifizierung - öffentlicher Endpunkt
        url = f"{zammad_url}/api/v1/version"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"   Zammad Version: {data.get('version', 'Unknown')}")
            except:
                print(f"   Version Endpunkt erreichbar")
        else:
            print(f"   Version Endpunkt: HTTP {response.status_code}")
            
    except Exception as e:
        print(f"   Version Check Error: {e}")

def main():
    """Hauptfunktion"""
    print("Zammad Token Debug Test")
    print("=" * 60)
    
    check_zammad_version()
    success = test_zammad_token_formats()
    
    print("\n" + "=" * 60)
    if success:
        print("Token funktioniert! Problem liegt woanders.")
    else:
        print("Token funktioniert nicht.")
        print("\nLösungsvorschläge:")
        print("1. Neuen Token in Zammad erstellen")
        print("2. Prüfen ob Token-Berechtigung korrekt ist")
        print("3. Zammad-Logs prüfen")
        print("4. Andere Authentifizierungs-Methode versuchen")

if __name__ == "__main__":
    main()
