# Snipe-IT zu Zammad Integration - Setup Anleitung

Diese Integration erstellt automatisch Tickets in Zammad für Geräte, die in Snipe-IT für ein Audit fällig sind.

## 🎯 Was macht die Integration?

- Prüft täglich alle Geräte in Snipe-IT auf fällige Audits
- Erstellt automatisch Tickets in Zammad für jedes fällige Gerät
- Verhindert doppelte Tickets durch intelligente Prüfung
- Enthält alle wichtigen Geräteinformationen im Ticket

## 📋 Voraussetzungen

1. **Snipe-IT** läuft und ist erreichbar
2. **Zammad** läuft und ist erreichbar  
3. **Python 3.6+** ist installiert
4. **API-Token** für beide Systeme

## 🚀 Setup Schritt für Schritt

### Schritt 1: API-Token erstellen

#### Snipe-IT API-Token:
1. In Snipe-IT anmelden als Administrator
2. Gehe zu **Admin → API**
3. Klicke auf **"Create New Token"**
4. Gib einen Namen ein (z.B. "Zammad Integration")
5. Kopiere den generierten Token

#### Zammad API-Token:
1. In Zammad anmelden
2. Gehe zu **Profil → Token Access**
3. Erstelle einen neuen Token
4. Kopiere den generierten Token

### Schritt 2: Konfiguration

1. Öffne die Datei `integration.env`
2. Trage deine echten Werte ein:

```env
# Snipe-IT Konfiguration
SNIPE_IT_URL=http://localhost:8080
SNIPE_IT_API_TOKEN=eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJhdWQiOiIxIiwianRpIjoiMmE1MWU0NWU1MjFmOWI1ZTc0YzM2YWY0ZTA0YjhlOTI4ODliYjcyYzg2MDk5OGQ2MjUzYjdiNDhjNGJhNTM2ZDQ4MDExOWFiNTI4ZDliYTEiLCJpYXQiOjE3NTUwNjk2NTIuNDYzMzM4LCJuYmYiOjE3NTUwNjk2NTIuNDYzMzQsImV4cCI6MjIyODQ1NTI1Mi40NTI2MjgsInN1YiI6IjEiLCJzY29wZXMiOltdfQ.o5ZJvJ6LIs1H9aH-_azU-hGlrgwyTYABFhyP7p2gGUmOw6IdAzbHNEiSgZGbXSIci0pckApRQxiH1evzA_5XpOuc5OHSkLftd6CTIYAkoXRUT--WcT95n4NBoBVgc-no25uOAaRJJRYcDYuSnh03MRCgPBqo0WSW8a1YeMgpUhxxWnBU6THlpl4fGF_X2GNPxsMLthfUu2l0MWCd-qKUk9Peh-emTRZlnfvxk2sjKOK3Y5q-QjJSiB2fN35DyEP9KmaQ8e2IEMhWAE3KY9g2Q4rDXjaDotOFFGNJ1wJcb33h8Zj9p258VVEzuMmS0F1dkqbd85Lk0bTSSqNcp_iY3jMRmfXpGGlR9Rs5BzQateWhtMfe14v3Pk-dtZPXEbgGmubbIeCPCvpuTGMEvLUhTJIioO7NtDgFxXEybO1GWXS21yLhDPi5KKc0OtkwGK_GvMNePSkV-9Q1-xmpt-z69HD1nikG-i6SWh1wMqxzQyRBp-HjV3iKVxykGs9qk4KuV2gxdES9MkWB4RH-_i4r_XI_YBvDMs7rPKNYtpnY3zatcLhX-DHW5HAahIxTeZUqRVWYSPDg8kJbqpsK0x8ptHbC-E3_2EoK5QxdhcXOYA3uh23fHoSbX3G6o8yw-ihe_1YKiy6wAd5dXjUS1NGLBZUCHqLc_-mIcEx1f412hno

# Zammad Konfiguration  
ZAMMAD_URL=http://localhost:8081
ZAMMAD_API_TOKEN=RzT6hmra1vq3WAIuWUbSConqk-fnUfF91RZRzbC8k734RlvL58P8Hlw3hxnOFVqX

# Optional: E-Mail für System-Tickets
SYSTEM_EMAIL=system@deinefirma.com
```

### Schritt 3: Test der Verbindung

Führe den Test-Script aus:
```bash
python test_integration_setup.py
```

Wenn alles korrekt konfiguriert ist, siehst du:
```
🎉 All tests passed! Your integration is ready to run.
```

### Schritt 4: Erste Ausführung

Teste die Integration manuell:
```bash
python snipe_zammad_integration.py
```

## 🔄 Automatisierung einrichten

### Windows (Aufgabenplanung)

1. **Windows-Taste + R** drücken, `taskschd.msc` eingeben
2. **"Aufgabe erstellen"** klicken
3. **Allgemein-Tab:**
   - Name: "Snipe-IT Audit Integration"
   - Beschreibung: "Erstellt Zammad-Tickets für fällige Audits"
   - "Unabhängig von der Benutzeranmeldung ausführen" wählen

4. **Trigger-Tab:**
   - **"Neu"** klicken
   - Täglich um 09:00 Uhr einstellen

5. **Aktionen-Tab:**
   - **"Neu"** klicken
   - Programm: `python`
   - Argumente: `snipe_zammad_integration.py`
   - Starten in: `D:\snipe-it` (dein Pfad)

6. **OK** klicken und Administrator-Passwort eingeben

### Alternative: Batch-Datei verwenden

Die mitgelieferte `run_integration.bat` kann auch verwendet werden:

1. Rechtsklick auf `run_integration.bat` → **"Als Administrator ausführen"**
2. In der Aufgabenplanung diese Batch-Datei statt Python direkt verwenden

## 📊 Ticket-Format

Jedes erstellte Ticket enthält:

- **Titel:** "Audit fällig: [Gerätename] ([Asset-Tag])"
- **Beschreibung:** Detaillierte Geräteinformationen
- **Priorität:** Normal
- **Status:** Offen
- **Gruppe:** Wird automatisch zugewiesen

## 🔧 Fehlerbehebung

### "API-Token ungültig"
- Prüfe, ob der Token korrekt kopiert wurde
- Stelle sicher, dass der Token nicht abgelaufen ist
- Teste mit `test_integration_setup.py`

### "Verbindung fehlgeschlagen"
- Prüfe, ob Snipe-IT/Zammad läuft
- Überprüfe die URLs in `integration.env`
- Teste die URLs im Browser

### "Keine Geräte gefunden"
- Das ist normal, wenn keine Audits fällig sind
- Prüfe in Snipe-IT unter **Berichte → Audit-Bericht**

## 📝 Logs

Die Integration erstellt automatisch Logs im `logs/` Ordner:
- `integration_YYYY-MM-DD.log` - Tägliche Ausführungsprotokolle

## 🆘 Support

Bei Problemen:
1. Führe `test_integration_setup.py` aus
2. Prüfe die Log-Dateien
3. Stelle sicher, dass beide Systeme erreichbar sind
4. Überprüfe die API-Token

## 📈 Erweiterte Konfiguration

### Audit-Intervall anpassen
In Snipe-IT können Sie unter **Admin → Einstellungen → Audits** das Standard-Audit-Intervall festlegen.

### E-Mail-Benachrichtigungen
Die Integration kann erweitert werden, um zusätzlich E-Mails zu versenden.

### Mehrere Zammad-Gruppen
Das Script kann angepasst werden, um Tickets verschiedenen Gruppen zuzuweisen basierend auf Gerätetyp oder Standort.
