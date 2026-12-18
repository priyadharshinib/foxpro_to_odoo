# Asks the user to pick the folder with the FoxPro .DBF files and saves it to config.json
Add-Type -AssemblyName System.Windows.Forms
$d = New-Object System.Windows.Forms.FolderBrowserDialog
$d.Description = 'Select the folder that contains the FoxPro .DBF files'
if ($d.ShowDialog() -eq 'OK') {
    @{ folder = $d.SelectedPath } | ConvertTo-Json | Set-Content -Encoding ascii config.json
}
