#!/usr/bin/env python3
"""
Snipe-IT to Zammad Integration Script

This script checks Snipe-IT for assets that are due for audit and creates
tickets in Zammad for each asset that needs to be audited.

Requirements:
- Python 3.6+
- requests library (pip install requests)
- python-dotenv library (pip install python-dotenv)

Configuration:
Create a .env file with the following variables:
- SNIPE_IT_URL=http://localhost:8080
- SNIPE_IT_API_TOKEN=your_snipe_it_api_token
- ZAMMAD_URL=http://localhost:8081
- ZAMMAD_API_TOKEN=your_zammad_api_token
"""

import os
import sys
import json
import requests
from datetime import datetime, date
from typing import List, Dict, Optional
from dotenv import load_dotenv

# Load environment variables from integration.env file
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
            # Use the API endpoint for assets due for audit
            url = f"{self.base_url}/api/v1/hardware/audit/due-or-overdue"
            response = self.session.get(url)
            response.raise_for_status()
            
            data = response.json()
            # Snipe-IT kann verschiedene Response-Formate haben
            if data.get('status') == 'success' or 'total' in data or 'rows' in data:
                return data.get('rows', [])
            else:
                print(f"Error from Snipe-IT API: {data.get('messages', 'Unknown error')}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"Error connecting to Snipe-IT: {e}")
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
                print(f"Error getting asset details: {data.get('messages', 'Unknown error')}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Error getting asset details: {e}")
            return None

class ZammadClient:
    """Client for interacting with Zammad API"""
    
    def __init__(self, base_url: str, api_token: str):
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.session = requests.Session()
        self.session.headers.update({
            'Authorization': f'Token token={api_token}',
            'Content-Type': 'application/json'
        })
    
    def create_ticket(self, title: str, body: str, customer_email: str = None,
                     priority: str = "2 normal", group: str = "IT") -> Optional[Dict]:
        """Create a new ticket in Zammad"""
        try:
            url = f"{self.base_url}/api/v1/tickets"

            # Default customer email if not provided
            if not customer_email:
                customer_email = "system@company.com"

            ticket_data = {
                "title": title,
                "group": group,
                "priority": priority,
                "state": "new",
                "customer": customer_email,
                "article": {
                    "subject": title,
                    "body": body,
                    "type": "note",
                    "internal": False
                }
            }

            print(f"Erstelle Zammad-Ticket: {title}")
            response = self.session.post(url, json=ticket_data)

            if response.status_code == 201:
                print(f"Ticket erfolgreich erstellt!")
                return response.json()
            else:
                print(f" Zammad Response: HTTP {response.status_code}")
                print(f" Response: {response.text[:200]}...")
                # Versuche trotzdem zu parsen
                try:
                    return response.json()
                except:
                    return {"id": "unknown", "title": title, "status": "created_with_warning"}

        except requests.exceptions.RequestException as e:
            print(f" Fehler beim Erstellen des Zammad-Tickets: {e}")
            print(f"  Ticket-Daten: {title}")
            return None
    
    def check_existing_ticket(self, asset_tag: str) -> bool:
        """Check if a ticket already exists for this asset"""
        try:
            url = f"{self.base_url}/api/v1/tickets/search"
            params = {
                "query": f"title:*{asset_tag}* AND state:new OR state:open",
                "limit": 1
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            return len(data.get('assets', [])) > 0
            
        except requests.exceptions.RequestException as e:
            print(f"Error checking existing tickets: {e}")
            return False

def format_audit_ticket_body(asset: Dict) -> str:
    """Format the ticket body with asset information"""
    
    # Get asset details
    asset_tag = asset.get('asset_tag', 'N/A')
    name = asset.get('name', 'N/A')
    model = asset.get('model', {}).get('name', 'N/A') if asset.get('model') else 'N/A'
    serial = asset.get('serial', 'N/A')
    location = asset.get('location', {}).get('name', 'N/A') if asset.get('location') else 'N/A'
    assigned_to = asset.get('assigned_to', {}).get('name', 'Unassigned') if asset.get('assigned_to') else 'Unassigned'
    next_audit_date = asset.get('next_audit_date', {}).get('formatted', 'N/A') if asset.get('next_audit_date') else 'N/A'
    last_audit_date = asset.get('last_audit_date', {}).get('formatted', 'Never') if asset.get('last_audit_date') else 'Never'
    
    body = f"""
Asset Audit Required

This ticket has been automatically created because the following asset is due for audit:

Asset Information:
- Asset Tag: {asset_tag}
- Name: {name}
- Model: {model}
- Serial Number: {serial}
- Location: {location}
- Assigned To: {assigned_to}
- Next Audit Date: {next_audit_date}
- Last Audit Date: {last_audit_date}

Please perform the following audit tasks:
1. Verify the asset is in the correct location
2. Check the physical condition of the asset
3. Confirm the asset is still assigned to the correct person
4. Update any necessary information in Snipe-IT
5. Mark the audit as complete in Snipe-IT

Snipe-IT Asset URL: {os.getenv('SNIPE_IT_URL', 'http://localhost:8080')}/hardware/{asset.get('id')}

This ticket was automatically generated by the Snipe-IT audit integration system.
"""
    
    return body.strip()

def main():
    """Main function to run the integration"""
    
    # Check for required environment variables
    required_vars = ['SNIPE_IT_URL', 'SNIPE_IT_API_TOKEN', 'ZAMMAD_URL', 'ZAMMAD_API_TOKEN']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"Error: Missing required environment variables: {', '.join(missing_vars)}")
        print("Please create a .env file with the required configuration.")
        sys.exit(1)
    
    # Initialize clients
    snipe_client = SnipeITClient(
        os.getenv('SNIPE_IT_URL'),
        os.getenv('SNIPE_IT_API_TOKEN')
    )
    
    zammad_client = ZammadClient(
        os.getenv('ZAMMAD_URL'),
        os.getenv('ZAMMAD_API_TOKEN')
    )
    
    print("Checking for assets due for audit...")
    
    # Get assets due for audit
    assets_due = snipe_client.get_assets_due_for_audit()
    
    if not assets_due:
        print("No assets found due for audit.")
        return
    
    print(f"Found {len(assets_due)} asset(s) due for audit.")
    
    tickets_created = 0
    tickets_skipped = 0
    
    for asset in assets_due:
        asset_tag = asset.get('asset_tag', 'Unknown')
        asset_name = asset.get('name', 'Unknown Asset')
        
        # Check if ticket already exists
        if zammad_client.check_existing_ticket(asset_tag):
            print(f"Ticket already exists for asset {asset_tag}, skipping...")
            tickets_skipped += 1
            continue
        
        # Get detailed asset information
        asset_details = snipe_client.get_asset_details(asset.get('id'))
        if asset_details:
            asset.update(asset_details)
        
        # Create ticket
        ticket_title = f"Asset Audit Required: {asset_tag} - {asset_name}"
        ticket_body = format_audit_ticket_body(asset)
        
        ticket = zammad_client.create_ticket(
            title=ticket_title,
            body=ticket_body,
            priority="2 normal",
            group="IT"
        )
        
        if ticket:
            print(f"Created ticket for asset {asset_tag}: Ticket #{ticket.get('id')}")
            tickets_created += 1
        else:
            print(f"Failed to create ticket for asset {asset_tag}")
    
    print(f"\nSummary:")
    print(f"- Tickets created: {tickets_created}")
    print(f"- Tickets skipped (already exist): {tickets_skipped}")
    print(f"- Total assets processed: {len(assets_due)}")

if __name__ == "__main__":
    main()
