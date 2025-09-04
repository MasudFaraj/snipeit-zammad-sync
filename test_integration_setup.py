#!/usr/bin/env python3
"""
Test script to verify Snipe-IT and Zammad API connectivity for the integration.
This script helps you test both APIs before running the full integration.
"""

import os
import sys
import requests
from dotenv import load_dotenv

# Load environment variables from integration.env file
load_dotenv('integration.env')

def test_snipe_it_api():
    """Test Snipe-IT API connectivity"""
    print("🔧 Testing Snipe-IT API...")
    
    snipe_url = os.getenv('SNIPE_IT_URL')
    api_token = os.getenv('SNIPE_IT_API_TOKEN')
    
    if not snipe_url or not api_token:
        print(" Missing Snipe-IT configuration in integration.env")
        return False
    
    if api_token == 'your_snipe_it_api_token_here':
        print(" Please update SNIPE_IT_API_TOKEN in integration.env with your actual API token")
        return False
    
    try:
        headers = {
            'Authorization': f'Bearer {api_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
        
        # Test basic API connectivity
        url = f"{snipe_url}/api/v1/hardware"
        response = requests.get(url, headers=headers, params={'limit': 1})
        response.raise_for_status()
        
        data = response.json()
        # Snipe-IT gibt verschiedene Response-Formate zurück
        if 'total' in data or 'rows' in data or data.get('status') == 'success':
            print(f" Successfully connected to Snipe-IT at {snipe_url}")
            print(f" Total assets: {data.get('total', 'Unknown')}")

            # Test audit endpoint
            audit_url = f"{snipe_url}/api/v1/hardware/audit/due-or-overdue"
            audit_response = requests.get(audit_url, headers=headers)

            if audit_response.status_code == 200:
                try:
                    audit_data = audit_response.json()
                    due_count = audit_data.get('total', 0)
                    print(f" Audit endpoint working - {due_count} assets due for audit")
                except:
                    print(f" Audit endpoint accessible (response format may vary)")
            else:
                print(f" Audit endpoint returned HTTP {audit_response.status_code}")

            return True
        else:
            print(f" Error from Snipe-IT API: {data.get('messages', 'Unknown error')}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f" Error connecting to Snipe-IT: {e}")
        return False

def test_zammad_api():
    """Test Zammad API connectivity"""
    print("\n🎫 Testing Zammad API...")
    
    zammad_url = os.getenv('ZAMMAD_URL')
    api_token = os.getenv('ZAMMAD_API_TOKEN')
    
    if not zammad_url or not api_token:
        print(" Missing Zammad configuration in integration.env")
        return False
    
    try:
        headers = {
            'Authorization': f'Token token={api_token}',
            'Content-Type': 'application/json'
        }

        # Test basic API connectivity
        url = f"{zammad_url}/api/v1/tickets"
        response = requests.get(url, headers=headers, params={'per_page': 1}, timeout=10)

        if response.status_code == 200:
            print(f" Successfully connected to Zammad at {zammad_url}")
            try:
                data = response.json()
                print(f"   API working - can access tickets")
            except:
                print(f"   API accessible")
            return True
        elif response.status_code == 401:
            print(" Zammad API authentication failed - check your API token")
            print(f"   Response: {response.text[:100]}...")
            return False
        else:
            print(f" Zammad API returned status code: {response.status_code}")
            print(f"   Response: {response.text[:100]}...")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f" Error connecting to Zammad: {e}")
        return False

def main():
    """Main function to test both APIs"""
    print(" Snipe-IT to Zammad Integration Setup Test")
    print("=" * 60)
    
    # Check if integration.env exists
    if not os.path.exists('integration.env'):
        print(" integration.env file not found!")
        print(" Please copy integration.env.example to integration.env and configure it.")
        sys.exit(1)
    
    snipe_ok = test_snipe_it_api()
    zammad_ok = test_zammad_api()
    
    print("\n" + "=" * 60)
    if snipe_ok and zammad_ok:
        print(" All tests passed! Your integration is ready to run.")
        print(" You can now run: python snipe_zammad_integration.py")
    else:
        print(" Some tests failed. Please fix the issues above before running the integration.")
        
        if not snipe_ok:
            print("\nTo fix Snipe-IT issues:")
            print("   1. Make sure Snipe-IT is running")
            print("   2. Create an API token in Snipe-IT (Admin → API)")
            print("   3. Update SNIPE_IT_API_TOKEN in integration.env")
            
        if not zammad_ok:
            print("\nTo fix Zammad issues:")
            print("   1. Make sure Zammad is running")
            print("   2. Create an API token in Zammad (Profile → Token Access)")
            print("   3. Update ZAMMAD_API_TOKEN in integration.env")

if __name__ == "__main__":
    main()
