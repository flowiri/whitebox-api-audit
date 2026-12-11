# Install the offsec-skills plugin (skills: whitebox-api-audit, website-crawler) at user scope (all projects) with marketplace auto-update enabled.
# Run:  irm https://raw.githubusercontent.com/flowiri/offsec-skills/main/scripts/install.ps1 | iex
#   or: powershell -ExecutionPolicy Bypass -File scripts\install.ps1
# ASCII only, no BOM: a BOM breaks `irm | iex`.
$ErrorActionPreference = 'Stop'
$name = 'offsec-skills'
$repo = 'flowiri/offsec-skills'

if (-not (Get-Command claude -ErrorAction SilentlyContinue)) { throw 'claude command not found. Install Claude Code first.' }

# 1. Add the marketplace and install the plugin (user scope)
claude plugin marketplace add $repo --scope user
if ($LASTEXITCODE -ne 0) { throw 'Adding the marketplace failed.' }
claude plugin install "$name@$name" --scope user
if ($LASTEXITCODE -ne 0) { throw 'Installing the plugin failed.' }

# 2. Turn on auto-update in ~/.claude/settings.json (the CLI has no flag for it)
$settings = Join-Path $env:USERPROFILE '.claude\settings.json'
Copy-Item $settings "$settings.bak" -Force
$json = Get-Content $settings -Raw -Encoding UTF8 | ConvertFrom-Json
$entry = $json.extraKnownMarketplaces.$name
if (-not $entry) { throw "Marketplace $name not found in $settings." }
$entry | Add-Member -NotePropertyName autoUpdate -NotePropertyValue $true -Force
$out = $json | ConvertTo-Json -Depth 32
[System.IO.File]::WriteAllText($settings, $out, (New-Object System.Text.UTF8Encoding($false)))

Write-Host "Installed $name@$name (user scope) with auto-update on. Previous settings saved to $settings.bak"
Write-Host 'Open a new Claude Code session to use it.'
