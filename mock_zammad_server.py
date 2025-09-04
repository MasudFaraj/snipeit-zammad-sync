#!/usr/bin/env python3
"""
Mock Zammad Server for Testing the Integration

This creates a simple HTTP server that mimics Zammad's API endpoints
so you can test the integration without setting up a full Zammad instance.
"""

import json
import uuid
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading

class MockZammadHandler(BaseHTTPRequestHandler):
    # Store tickets in memory
    tickets = []
    ticket_counter = 1
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/api/v1/tickets':
            self.handle_get_tickets()
        elif path.startswith('/api/v1/tickets/search'):
            self.handle_search_tickets(parsed_path.query)
        else:
            self.send_error(404, "Not Found")
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        if path == '/api/v1/tickets':
            self.handle_create_ticket()
        else:
            self.send_error(404, "Not Found")
    
    def handle_get_tickets(self):
        """Return all tickets"""
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        
        response = {
            "tickets": self.tickets,
            "total": len(self.tickets)
        }
        
        self.wfile.write(json.dumps(response, indent=2).encode())
    
    def handle_search_tickets(self, query_string):
        """Search for tickets"""
        query_params = parse_qs(query_string)
        search_query = query_params.get('query', [''])[0]
        
        # Simple search - look for asset tags in titles
        matching_tickets = []
        if search_query:
            for ticket in self.tickets:
                if search_query.lower() in ticket.get('title', '').lower():
                    matching_tickets.append(ticket)
        
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        
        response = {
            "assets": matching_tickets,  # Zammad uses "assets" for search results
            "total": len(matching_tickets)
        }
        
        self.wfile.write(json.dumps(response, indent=2).encode())
    
    def handle_create_ticket(self):
        """Create a new ticket"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            ticket_data = json.loads(post_data.decode('utf-8'))
            
            # Create new ticket
            new_ticket = {
                "id": self.ticket_counter,
                "title": ticket_data.get("title", "No Title"),
                "group": ticket_data.get("group", "IT"),
                "priority": ticket_data.get("priority", "2 normal"),
                "state": ticket_data.get("state", "new"),
                "customer": ticket_data.get("customer", "system@company.com"),
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "article": ticket_data.get("article", {})
            }
            
            self.tickets.append(new_ticket)
            self.ticket_counter += 1
            
            print(f"Created ticket #{new_ticket['id']}: {new_ticket['title']}")
            
            self.send_response(201)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            self.wfile.write(json.dumps(new_ticket, indent=2).encode())
            
        except json.JSONDecodeError:
            self.send_error(400, "Invalid JSON")
        except Exception as e:
            print(f"Error creating ticket: {e}")
            self.send_error(500, "Internal Server Error")
    
    def log_message(self, format, *args):
        """Override to reduce log noise"""
        pass

def run_mock_server(port=8081):
    """Run the mock Zammad server"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, MockZammadHandler)
    
    print(f"Mock Zammad Server running on http://localhost:{port}")
    print(" Available endpoints:")
    print(f"   GET  http://localhost:{port}/api/v1/tickets")
    print(f"   POST http://localhost:{port}/api/v1/tickets")
    print(f"   GET  http://localhost:{port}/api/v1/tickets/search")
    print("\nUse this configuration in your integration.env:")
    print(f"   ZAMMAD_URL=http://localhost:{port}")
    print(f"   ZAMMAD_API_TOKEN=mock_token_12345")
    print("\n  Press Ctrl+C to stop the server")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down mock server...")
        httpd.shutdown()

if __name__ == "__main__":
    run_mock_server()
