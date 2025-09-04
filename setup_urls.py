#!/usr/bin/env python3
"""
Interaktives Setup-Skript zum Finden der richtigen URLs für Snipe-IT und Zammad
"""

import os
import sys
import requests
from urllib.parse import urlparse

def test_url(url, description):
    """Testet eine URL und gibt das Ergebnis zurück"""
    try:
        print(f"  Teste {url}...")
        response = requests.get(url, timeout=5, verify=False)
        if response.status_code == 200:
            print(f"  ✅ {description} erreichbar unter {url}")
            return True
        else:
            print(f"  ⚠️  {description} antwortet mit HTTP {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"  ❌ Verbindung zu {url} fehlgeschlagen")
        return False
    except requests.exceptions.Timeout:
        print(f"  ❌ Timeout bei {url}")
        return False
    except Exception as e:
        print(f"  ❌ Fehler bei {url}: {e}")
        return False

def find_snipe_it():
    """Hilft beim Finden der Snipe-IT URL"""
    print("\n🔧 Snipe-IT URL finden")
    print("=" * 40)
    
    # Häufige URLs testen
    common_urls = [
        "http://localhost:8080",
        "http://localhost:80",
        "http://localhost:8000",
        "http://127.0.0.1:8080",
        "http://snipe-it.local",
        "https://localhost:8080",
    ]
    
    print("Teste häufige URLs...")
    for url in common_urls:
        if test_url(url, "Snipe-IT"):
            return url
    
    # Manuelle Eingabe
    print("\nAutomatische Erkennung fehlgeschlagen.")
    print("Bitte geben Sie die URL ein, über die Sie normalerweise auf Snipe-IT zugreifen:")
    print("(z.B. http://localhost:8080, http://snipe-it.local, https://snipe.ihrefirma.de)")
    
    while True:
        url = input("Snipe-IT URL: ").strip()
        if not url:
            continue
            
        # URL validieren
        try:
            parsed = urlparse(url)
            if not parsed.scheme:
                url = "http://" + url
            
            if test_url(url, "Snipe-IT"):
                return url
            else:
                retry = input("URL nicht erreichbar. Nochmal versuchen? (j/n): ").lower()
                if retry != 'j':
                    break
        except Exception as e:
            print(f"Ungültige URL: {e}")
    
    return None

def find_zammad():
    """Hilft beim Finden der Zammad URL"""
    print("\n🎫 Zammad URL finden")
    print("=" * 40)
    
    # Häufige URLs testen
    common_urls = [
        "http://localhost:8081",
        "http://localhost:3000",
        "http://localhost:80",
        "http://127.0.0.1:8081",
        "http://zammad.local",
        "https://localhost:8081",
    ]
    
    print("Teste häufige URLs...")
    for url in common_urls:
        if test_url(url, "Zammad"):
            return url
    
    # Manuelle Eingabe
    print("\nAutomatische Erkennung fehlgeschlagen.")
    print("Bitte geben Sie die URL ein, über die Sie normalerweise auf Zammad zugreifen:")
    print("(z.B. http://localhost:8081, http://zammad.local, https://support.ihrefirma.de)")
    
    while True:
        url = input("Zammad URL: ").strip()
        if not url:
            continue
            
        # URL validieren
        try:
            parsed = urlparse(url)
            if not parsed.scheme:
                url = "http://" + url
            
            if test_url(url, "Zammad"):
                return url
            else:
                retry = input("URL nicht erreichbar. Nochmal versuchen? (j/n): ").lower()
                if retry != 'j':
                    break
        except Exception as e:
            print(f"Ungültige URL: {e}")
    
    return None

def update_integration_env(snipe_url, zammad_url):
    """Aktualisiert die integration.env Datei mit den gefundenen URLs"""
    try:
        # Aktuelle Datei lesen
        with open('integration.env', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # URLs ersetzen
        lines = content.split('\n')
        for i, line in enumerate(lines):
            if line.startswith('SNIPE_IT_URL='):
                lines[i] = f'SNIPE_IT_URL={snipe_url}'
            elif line.startswith('ZAMMAD_URL='):
                lines[i] = f'ZAMMAD_URL={zammad_url}'
        
        # Datei schreiben
        with open('integration.env', 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        
        print(f"\n✅ integration.env aktualisiert:")
        print(f"   SNIPE_IT_URL={snipe_url}")
        print(f"   ZAMMAD_URL={zammad_url}")
        return True
        
    except Exception as e:
        print(f"\n❌ Fehler beim Aktualisieren der integration.env: {e}")
        return False

def main():
    """Hauptfunktion"""
    print("🚀 Snipe-IT zu Zammad Integration - URL Setup")
    print("=" * 60)
    print("Dieses Skript hilft Ihnen dabei, die richtigen URLs für")
    print("Snipe-IT und Zammad zu finden und zu konfigurieren.")
    print()
    
    # Prüfen ob integration.env existiert
    if not os.path.exists('integration.env'):
        print("❌ integration.env Datei nicht gefunden!")
        print("Bitte stellen Sie sicher, dass Sie im richtigen Verzeichnis sind.")
        sys.exit(1)
    
    # URLs finden
    snipe_url = find_snipe_it()
    if not snipe_url:
        print("\n❌ Snipe-IT URL konnte nicht gefunden werden.")
        print("Bitte stellen Sie sicher, dass Snipe-IT läuft und erreichbar ist.")
        sys.exit(1)
    
    zammad_url = find_zammad()
    if not zammad_url:
        print("\n❌ Zammad URL konnte nicht gefunden werden.")
        print("Bitte stellen Sie sicher, dass Zammad läuft und erreichbar ist.")
        sys.exit(1)
    
    # integration.env aktualisieren
    if update_integration_env(snipe_url, zammad_url):
        print("\n🎉 Setup erfolgreich abgeschlossen!")
        print("\nNächste Schritte:")
        print("1. Führen Sie aus: python test_integration_setup.py")
        print("2. Bei Erfolg: python snipe_zammad_integration.py")
    else:
        print("\n❌ Setup fehlgeschlagen.")
        print("Bitte aktualisieren Sie die integration.env Datei manuell.")

if __name__ == "__main__":
    main()
