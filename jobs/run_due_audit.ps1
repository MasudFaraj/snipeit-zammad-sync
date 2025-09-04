$OutputEncoding = [System.Text.Encoding]::UTF8

$env:PYTHONIOENCODING = 'utf-8'

# Construct the full path to the Python script
$pythonScriptPath = "D:\snipe-it\due_audit_to_zammad.py"

# Execute the Python script
python.exe $pythonScriptPath
