#!/usr/bin/env python3
"""
Test verschiedene Snipe-IT API-Routen um die richtige zu finden
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv('integration.env')

def test_snipe_routes():
    """Teste verschiedene Snipe-IT API-Routen"""
    snipe_url = os.getenv('SNIPE_IT_URL')
    api_token = os.getenv('SNIPE_IT_API_TOKEN')
    
    headers = {
        'Authorization': f'Bearer {api_token}',
        'Accept': 'application/json',
        'Content-Type': 'application/json'
    }
    
    # Verschiedene API-Routen testen
    routes_to_test = [
        '/api/v1/hardware',
        '/api/v1/assets',
        '/api/v1/hardware?limit=1',
        '/api/v1/assets?limit=1',
        '/api/v1/hardware/audit/due',
        '/api/v1/hardware/audit/overdue',
        '/api/v1/hardware/audit/due-or-overdue',
        '/api/v1/version',
        '/api/v1/',
    ]
    
    print(f"Teste Snipe-IT API-Routen auf {snipe_url}")
    print("=" * 60)
    
    for route in routes_to_test:
        try:
            url = f"{snipe_url}{route}"
            print(f"\nTeste: {route}")
            
            response = requests.get(url, headers=headers, timeout=10)
            print(f"   Status: {response.status_code}")
            
            # Prüfe Content-Type
            content_type = response.headers.get('content-type', '')
            print(f"   Content-Type: {content_type}")
            
            if 'application/json' in content_type:
                try:
                    data = response.json()
                    print(f"   ✅ JSON Response!")
                    
                    if 'status' in data:
                        print(f"   Status: {data.get('status')}")
                    if 'total' in data:
                        print(f"   Total: {data.get('total')}")
                    if 'version' in data:
                        print(f"   Version: {data.get('version')}")
                    if 'rows' in data:
                        print(f"   Rows: {len(data.get('rows', []))}")
                        
                except Exception as e:
                    print(f"   JSON Parse Error: {e}")
            else:
                print(f"   Nicht JSON (HTML/Text)")
                # Zeige ersten Teil der Response
                text = response.text[:100].replace('\n', ' ')
                print(f"   Response: {text}...")
                
        except Exception as e:
            print(f"   Request Error: {e}")

if __name__ == "__main__":
    test_snipe_routes()
