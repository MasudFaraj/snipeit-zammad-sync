#$logFile = "D:\snipe-it\logs\due_to_zam.log"
#$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

#Add-Content $logFile "[$timestamp] Starte due_audit_to_zammad.py"

 #Script ausführen
#python "D:\snipe-it\due_audit_to_zammad.py" >> $logFile 2>&1

#$timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
#Add-Content $logFile "[$timestamp] Script beendet"l

#####

Set-Location -Path 'D:\snipe-it'
$env:PYTHONIOENCODING = 'utf-8'
if (-not (Test-Path 'D:\snipe-it\logs')) { New-Item -ItemType Directory -Path 'D:\snipe-it\logs' | Out-Null }
$log = 'D:\snipe-it\logs\due_to_zam.log'

if (Get-Command py -ErrorAction SilentlyContinue) {
 & py -3 '.\due_audit_to_zammad.py' 2>&1 | Out-File -FilePath $log -Append -Encoding utf8
}
elseif (Get-Command python -ErrorAction SilentlyContinue) {
 & python '.\due_audit_to_zammad.py' 2>&1 | Out-File -FilePath $log -Append -Encoding utf8
}
else {
 'Python nicht gefunden (py/python)' | Out-File -FilePath $log -Append -Encoding utf8
 exit 1
}