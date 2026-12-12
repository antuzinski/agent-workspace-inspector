param(
    [ValidateSet('codex','claude')] [string]$Client = 'codex',
    [switch]$Remove,
    [string]$ShortcutDirectory = [Environment]::GetFolderPath('Startup')
)
$ErrorActionPreference = 'Stop'
$name = if ($Client -eq 'codex') { 'Unsnooze Codex' } else { 'Unsnooze Claude' }
$linkPath = Join-Path $ShortcutDirectory "$name.lnk"
if ($Remove) {
    if (Test-Path -LiteralPath $linkPath) { Remove-Item -LiteralPath $linkPath }
    return
}
$node = (Get-Command node.exe).Source
if (-not (Test-Path -LiteralPath (Join-Path $PSScriptRoot 'node_modules'))) {
    throw 'Run npm ci in the unsnooze directory first.'
}
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($linkPath)
$link.TargetPath = (Get-Command powershell.exe).Source
$link.WorkingDirectory = $PSScriptRoot
$escapedNode = $node.Replace("'", "''")
$link.Arguments = "-NoProfile -NonInteractive -WindowStyle Hidden -Command `"Start-Process -WindowStyle Hidden -FilePath '$escapedNode' -ArgumentList 'bin/watch-limits.js $Client' -WorkingDirectory (Get-Location).Path`""
$link.Description = "$name quota monitor"
$link.Save()
Write-Output $linkPath
