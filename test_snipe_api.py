#!/usr/bin/env python3
"""
Test script to verify Snipe-IT API connectivity and check for assets due for audit.
This script helps you test the Snipe-IT part of the integration before setting up Zammad.
"""

import os
import sys
import json
import requests
from datetime import datetime, date
from typing import List, Dict, Optional

class SnipeITClient:
    """Client for interacting with Snipe-IT API"""
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJhdWQiOiIxIiwianRpIjoiMmE1MWU0NWU1MjFmOWI1ZTc0YzM2YWY0ZTA0YjhlOTI4ODliYjcyYzg2MDk5OGQ2MjUzYjdiNDhjNGJhNTM2ZDQ4MDExOWFiNTI4ZDliYTEiLCJpYXQiOjE3NTUwNjk2NTIuNDYzMzM4LCJuYmYiOjE3NTUwNjk2NTIuNDYzMzQsImV4cCI6MjIyODQ1NTI1Mi40NTI2MjgsInN1YiI6IjEiLCJzY29wZXMiOltdfQ.o5ZJvJ6LIs1H9aH-_azU-hGlrgwyTYABFhyP7p2gGUmOw6IdAzbHNEiSgZGbXSIci0pckApRQxiH1evzA_5XpOuc5OHSkLftd6CTIYAkoXRUT--WcT95n4NBoBVgc-no25uOAaRJJRYcDYuSnh03MRCgPBqo0WSW8a1YeMgpUhxxWnBU6THlpl4fGF_X2GNPxsMLthfUu2l0MWCd-qKUk9Peh-emTRZlnfvxk2sjKOK3Y5q-QjJSiB2fN35DyEP9KmaQ8e2IEMhWAE3KY9g2Q4rDXjaDotOFFGNJ1wJcb33h8Zj9p258VVEzuMmS0F1dkqbd85Lk0bTSSqNcp_iY3jMRmfXpGGlR9Rs5BzQateWhtMfe14v3Pk-dtZPXEbgGmubbIeCPCvpuTGMEvLUhTJIioO7NtDgFxXEybO1GWXS21yLhDPi5KKc0OtkwGK_GvMNePSkV-9Q1-xmpt-z69HD1nikG-i6SWh1wMqxzQyRBp-HjV3iKVxykGs9qk4KuV2gxdES9MkWB4RH-_i4r_XI_YBvDMs7rPKNYtpnY3zatcLhX-DHW5HAahIxTeZUqRVWYSPDg8kJbqpsK0x8ptHbC-E3_2EoK5QxdhcXOYA3uh23fHoSbX3G6o8yw-ihe_1YKiy6wAd5dXjUS1NGLBZUCHqLc_-mIcEx1f412hno}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
    
    def test_connection(self) -> bool:
        """Test the API connection"""
        try:
            url = f"{self.base_url}/api/v1/hardware"
            response = self.session.get(url, params={'limit': 1})
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                print(" Successfully connected to Snipe-IT API")
                return True
            else:
                print(f" Error from Snipe-IT API: {data.get('messages', 'Unknown error')}")
                return False
                
        except requests.exceptions.RequestException as e:
            print(f" Error connecting to Snipe-IT: {e}")
            return False
    
    def get_assets_due_for_audit(self) -> List[Dict]:
        """Get assets that are due or overdue for audit"""
        try:
            # Try the specific audit endpoint first
            url = f"{self.base_url}/api/v1/hardware/audit/due-or-overdue"
            response = self.session.get(url)
            
            if response.status_code == 404:
                # If that doesn't work, try getting all assets and filter
                print("  Audit endpoint not found, trying alternative method...")
                return self.get_all_assets_with_audit_dates()
            
            response.raise_for_status()
            data = response.json()
            
            if data.get('status') == 'success':
                return data.get('rows', [])
            else:
                print(f" Error from Snipe-IT API: {data.get('messages', 'Unknown error')}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f" Error getting assets due for audit: {e}")
            return []
    
    def get_all_assets_with_audit_dates(self) -> List[Dict]:
        """Get all assets and filter for those with audit dates"""
        try:
            url = f"{self.base_url}/api/v1/hardware"
            response = self.session.get(url, params={'limit': 500})
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                assets = data.get('rows', [])
                # Filter for assets with next_audit_date
                assets_with_audit = [asset for asset in assets if asset.get('next_audit_date')]
                print(f"  Found {len(assets_with_audit)} assets with audit dates out of {len(assets)} total assets")
                return assets_with_audit
            else:
                print(f" Error from Snipe-IT API: {data.get('messages', 'Unknown error')}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f" Error getting assets: {e}")
            return []
    
    def get_asset_details(self, asset_id: int) -> Optional[Dict]:
        """Get detailed information about a specific asset"""
        try:
            url = f"{self.base_url}/api/v1/hardware/{asset_id}"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data.get('payload', {})
            else:
                print(f" Error getting asset details: {data.get('messages', 'Unknown error')}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f" Error getting asset details: {e}")
            return None

def format_asset_info(asset: Dict) -> str:
    """Format asset information for display"""
    asset_tag = asset.get('asset_tag', 'N/A')
    name = asset.get('name', 'N/A')
    model = asset.get('model', {}).get('name', 'N/A') if asset.get('model') else 'N/A'
    serial = asset.get('serial', 'N/A')
    location = asset.get('location', {}).get('name', 'N/A') if asset.get('location') else 'N/A'
    assigned_to = asset.get('assigned_to', {}).get('name', 'Unassigned') if asset.get('assigned_to') else 'Unassigned'
    next_audit_date = asset.get('next_audit_date', {}).get('formatted', 'N/A') if asset.get('next_audit_date') else 'N/A'
    last_audit_date = asset.get('last_audit_date', {}).get('formatted', 'Never') if asset.get('last_audit_date') else 'Never'
    
    return f"""
📋 Asset: {asset_tag} - {name}
   Model: {model}
   Serial: {serial}
   Location: {location}
   Assigned To: {assigned_to}
   Next Audit: {next_audit_date}
   Last Audit: {last_audit_date}
"""

def main():
    """Main function to test the Snipe-IT integration"""
    
    print("🔧 Snipe-IT API Test Script")
    print("=" * 50)
    
    # Get configuration
    snipe_url = input("Enter Snipe-IT URL (default: http://localhost:8080): ").strip()
    if not snipe_url:
        snipe_url = "http://localhost:8080"
    
    api_token = input("Enter your Snipe-IT API token: ").strip()
    if not api_token:
        print(" API token is required!")
        sys.exit(1)
    
    print(f"\n🔗 Testing connection to {snipe_url}...")
    
    # Initialize client
    snipe_client = SnipeITClient(snipe_url, api_token)
    
    # Test connection
    if not snipe_client.test_connection():
        print("\n Failed to connect to Snipe-IT. Please check:")
        print("   - Snipe-IT is running")
        print("   - URL is correct")
        print("   - API token is valid")
        sys.exit(1)
    
    print("\nChecking for assets due for audit...")
    
    # Get assets due for audit
    assets_due = snipe_client.get_assets_due_for_audit()
    
    if not assets_due:
        print(" No assets found due for audit.")
        print("\nTo test the integration:")
        print("   1. Create some assets in Snipe-IT")
        print("   2. Set audit dates on the assets")
        print("   3. Run this script again")
        return
    
    print(f"\nFound {len(assets_due)} asset(s) due for audit:")
    print("=" * 50)
    
    for i, asset in enumerate(assets_due, 1):
        print(f"\n{i}. {format_asset_info(asset)}")
        
        # Get detailed information
        asset_details = snipe_client.get_asset_details(asset.get('id'))
        if asset_details:
            print(f"    Asset URL: {snipe_url}/hardware/{asset.get('id')}")
    
    print("\n" + "=" * 50)
    print(" Test completed successfully!")
    print("\nNext steps:")
    print("1. Set up Zammad (if not already done)")
    print("2. Get a Zammad API token")
    print("3. Create the integration.env file with both tokens")
    print("4. Run the full integration script: python snipe_zammad_integration.py")

if __name__ == "__main__":
    main()
