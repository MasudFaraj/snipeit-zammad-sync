#!/usr/bin/env python3
"""
Script to create test assets in Snipe-IT with audit dates for testing the integration.
"""

import os
import sys
import json
import requests
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional

class SnipeITClient:
    """Client for interacting with Snipe-IT API"""
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Bearer {api_token}',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
    
    def get_categories(self) -> List[Dict]:
        """Get available categories"""
        try:
            url = f"{self.base_url}/api/v1/categories"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data.get('rows', [])
            return []
        except:
            return []
    
    def get_manufacturers(self) -> List[Dict]:
        """Get available manufacturers"""
        try:
            url = f"{self.base_url}/api/v1/manufacturers"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data.get('rows', [])
            return []
        except:
            return []
    
    def get_models(self) -> List[Dict]:
        """Get available models"""
        try:
            url = f"{self.base_url}/api/v1/models"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data.get('rows', [])
            return []
        except:
            return []
    
    def get_status_labels(self) -> List[Dict]:
        """Get available status labels"""
        try:
            url = f"{self.base_url}/api/v1/statuslabels"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data.get('rows', [])
            return []
        except:
            return []
    
    def create_test_asset(self, asset_data: Dict) -> Optional[Dict]:
        """Create a test asset"""
        try:
            url = f"{self.base_url}/api/v1/hardware"
            response = self.session.post(url, json=asset_data)
            response.raise_for_status()
            
            data = response.json()
            if data.get('status') == 'success':
                return data.get('payload', {})
            else:
                print(f"❌ Error creating asset: {data.get('messages', 'Unknown error')}")
                return None
        except requests.exceptions.RequestException as e:
            print(f"❌ Error creating asset: {e}")
            return None

def main():
    """Main function to create test assets"""
    
    print("🔧 Create Test Assets for Audit Integration")
    print("=" * 50)
    
    # Get configuration
    snipe_url = input("Enter Snipe-IT URL (default: http://localhost:8080): ").strip()
    if not snipe_url:
        snipe_url = "http://localhost:8080"
    
    api_token = input("Enter your Snipe-IT API token: ").strip()
    if not api_token:
        print("❌ API token is required!")
        sys.exit(1)
    
    # Initialize client
    snipe_client = SnipeITClient(snipe_url, api_token)
    
    print("\n🔍 Getting available categories, manufacturers, models, and status labels...")
    
    categories = snipe_client.get_categories()
    manufacturers = snipe_client.get_manufacturers()
    models = snipe_client.get_models()
    status_labels = snipe_client.get_status_labels()
    
    if not categories or not manufacturers or not models or not status_labels:
        print("❌ Could not retrieve required data. Please ensure:")
        print("   - You have at least one category")
        print("   - You have at least one manufacturer")
        print("   - You have at least one model")
        print("   - You have at least one status label")
        print("   - Your API token has the necessary permissions")
        return
    
    # Use the first available options
    category_id = categories[0]['id']
    manufacturer_id = manufacturers[0]['id']
    model_id = models[0]['id']
    status_id = status_labels[0]['id']
    
    print(f"✅ Using category: {categories[0]['name']}")
    print(f"✅ Using manufacturer: {manufacturers[0]['name']}")
    print(f"✅ Using model: {models[0]['name']}")
    print(f"✅ Using status: {status_labels[0]['name']}")
    
    # Create test assets with different audit dates
    test_assets = [
        {
            "asset_tag": "TEST-AUDIT-001",
            "name": "Test Laptop - Due Today",
            "model_id": model_id,
            "status_id": status_id,
            "next_audit_date": date.today().strftime('%Y-%m-%d'),
            "notes": "Test asset created for audit integration testing - due today"
        },
        {
            "asset_tag": "TEST-AUDIT-002", 
            "name": "Test Desktop - Overdue",
            "model_id": model_id,
            "status_id": status_id,
            "next_audit_date": (date.today() - timedelta(days=5)).strftime('%Y-%m-%d'),
            "notes": "Test asset created for audit integration testing - overdue"
        },
        {
            "asset_tag": "TEST-AUDIT-003",
            "name": "Test Monitor - Due Soon",
            "model_id": model_id,
            "status_id": status_id,
            "next_audit_date": (date.today() + timedelta(days=2)).strftime('%Y-%m-%d'),
            "notes": "Test asset created for audit integration testing - due soon"
        }
    ]
    
    print(f"\n📝 Creating {len(test_assets)} test assets...")
    
    created_count = 0
    for asset_data in test_assets:
        print(f"\n🔨 Creating asset: {asset_data['asset_tag']}")
        
        created_asset = snipe_client.create_test_asset(asset_data)
        if created_asset:
            print(f"✅ Created asset ID: {created_asset.get('id')}")
            created_count += 1
        else:
            print(f"❌ Failed to create asset: {asset_data['asset_tag']}")
    
    print(f"\n" + "=" * 50)
    print(f"✅ Successfully created {created_count} out of {len(test_assets)} test assets!")
    
    if created_count > 0:
        print("\n🎉 Test assets are ready!")
        print("Now you can:")
        print("1. Run the test script: python test_snipe_api.py")
        print("2. Set up Zammad and run the full integration")
        print("3. Check the created assets in Snipe-IT web interface")
    else:
        print("\n❌ No assets were created. Please check:")
        print("   - Your API token has create permissions")
        print("   - The required categories, manufacturers, models exist")
        print("   - Snipe-IT is properly configured")

if __name__ == "__main__":
    main()
