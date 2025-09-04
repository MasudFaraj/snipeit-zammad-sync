# 🔄 Zammad ↔ Snipe-IT Integration

Dieses Projekt verbindet Snipe-IT (Asset Management) mit Zammad (Ticket System), um die Verwaltung von Gerätesicherheitsprüfungen zu automatisieren.

Funktionen
1. Fällige Prüfungen → Tickets in Zammad

Assets in Snipe-IT, deren next_audit_date erreicht oder überschritten ist, werden regelmäßig abgefragt.

Für jedes fällige Asset wird automatisch ein Ticket in Zammad erstellt.

Der Titel des Tickets enthält die Asset-Information (z. B. Audit fällig: Monitor (ASSETTAG123)).

So entsteht eine automatische To-do-Liste für anstehende Prüfungen.

2. Geschlossene Tickets → neues Prüfdatum in Snipe-IT

Das Script überwacht geschlossene Tickets in Zammad.

Erkennt es ein Ticket, das einem Asset in Snipe-IT zugeordnet ist, wird dort automatisch das Feld next_audit_date angepasst.

Standard: +24 Monate ab Abschlussdatum.

Dadurch sind Assets, die erfolgreich geprüft wurden, automatisch mit dem nächsten Prüftermin versehen.

 3. Workflow im Überblick

-Scheduler (z. B. Windows Task Scheduler oder cron) ruft regelmäßig das Script auf.

-Script fragt Snipe-IT nach fälligen Assets ab.

-Fällige Assets erzeugen automatisch Tickets in Zammad.

-Wenn ein Ticket in Zammad geschlossen wird, setzt das Script in Snipe-IT ein neues Prüfdatum.

