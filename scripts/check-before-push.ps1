# Kiểm tra repo trước khi push. Chạy: powershell -File scripts\check-before-push.ps1 [-BuildZip]
# Thoát với mã 1 nếu có lỗi chặn push.
param([switch]$BuildZip)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$plugin = 'plugins/offsec-skills'
$skill = "$plugin/skills/whitebox-api-audit"
$skillNames = @('whitebox-api-audit', 'website-crawler')
$errors = @()
$warnings = @()

# 1. JSON hợp lệ
foreach ($f in @('.claude-plugin/marketplace.json', "$plugin/.claude-plugin/plugin.json")) {
    try { Get-Content $f -Raw -Encoding UTF8 | ConvertFrom-Json | Out-Null }
    catch { $errors += "JSON không hợp lệ: $f" }
}
$version = (Get-Content "$plugin/.claude-plugin/plugin.json" -Raw -Encoding UTF8 | ConvertFrom-Json).version

# 2. Mỗi SKILL.md: không BOM, có frontmatter name (trùng tên thư mục)/description
foreach ($s in $skillNames) {
    $md = "$plugin/skills/$s/SKILL.md"
    if (-not (Test-Path $md)) { $errors += "Thiếu $md"; continue }
    $bytes = [System.IO.File]::ReadAllBytes((Join-Path $root $md))
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { $errors += "$md có BOM (frontmatter có thể không được nhận)" }
    $skillText = Get-Content $md -Raw -Encoding UTF8
    if ($skillText -notmatch "(?s)^---\s*\r?\nname:\s*$([regex]::Escape($s))\s*\r?\ndescription:\s*\S.*?\r?\n---") { $errors += "$md thiếu frontmatter name/description" }
}

# 3. Hai bản audit-verifier phải giống nhau (bản trong plugin cho subagent, bản trong skill cho dùng độc lập)
$a = (Get-FileHash "$plugin/agents/audit-verifier.md").Hash
$b = (Get-FileHash "$skill/agents/audit-verifier.md").Hash
if ($a -ne $b) { $errors += "audit-verifier.md lệch giữa $plugin/agents/ và $skill/agents/ – sửa một bản thì copy sang bản còn lại" }

# 4. Từ khóa cấm (tên khách hàng, domain, tên dự án) – đọc từ .denylist.txt (không commit)
$files = Get-ChildItem -Recurse -File -Path $root | Where-Object { $_.FullName -notmatch '\\\.git\\|\\dist\\' -and $_.Name -ne '.denylist.txt' }
if (Test-Path '.denylist.txt') {
    $terms = Get-Content '.denylist.txt' -Encoding UTF8 | Where-Object { $_.Trim() -and -not $_.StartsWith('#') }
    foreach ($t in $terms) {
        $hits = $files | Select-String -SimpleMatch -Pattern $t.Trim() -List
        foreach ($h in $hits) { $errors += "Từ khóa cấm '$($t.Trim())' trong $($h.Path.Substring($root.Length + 1)):$($h.LineNumber)" }
    }
} else {
    $warnings += 'Chưa có .denylist.txt – không kiểm được tên khách hàng/dự án. Tạo file, mỗi dòng một từ khóa.'
}

# 5. Mẫu secret phổ biến
$secretPatterns = @(
    '(?i)(password|passwd|secret|api[_-]?key|client[_-]?secret|token)\s*[:=]\s*["'']?[A-Za-z0-9+/_\-]{16,}',
    'AKIA[0-9A-Z]{16}',
    'ghp_[A-Za-z0-9]{36}',
    '-----BEGIN [A-Z ]*PRIVATE KEY-----',
    'eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.'
)
foreach ($p in $secretPatterns) {
    $hits = $files | Select-String -Pattern $p
    foreach ($h in $hits) { $errors += "Nghi secret trong $($h.Path.Substring($root.Length + 1)):$($h.LineNumber)" }
}

# 6. Đã tăng version chưa (so với origin/main, nếu có)
if (Test-Path '.git') {
    # PowerShell 5.1 + ErrorActionPreference=Stop coi stderr của git là lỗi, nên tạm hạ xuống cho cả khối.
    $ErrorActionPreference = 'Continue'
    $remoteJson = git show "origin/main:$plugin/.claude-plugin/plugin.json" 2>$null
    $showExit = $LASTEXITCODE
    if ($showExit -eq 0 -and $remoteJson) {
        $remoteVersion = ($remoteJson -join "`n" | ConvertFrom-Json).version
        $changed = git diff --name-only 'origin/main' -- plugins 2>$null
        if ($changed -and $remoteVersion -eq $version) { $errors += "plugins/ đã đổi nhưng version vẫn là $version – tăng version trong plugin.json và ghi CHANGELOG.md" }
    }
    $ErrorActionPreference = 'Stop'
}

# 7. (Tùy chọn) Đóng gói zip skill độc lập cho claude.ai / cài tay
if ($BuildZip -and $errors.Count -eq 0) {
    New-Item -ItemType Directory -Force dist | Out-Null
    foreach ($s in $skillNames) {
        $zip = "dist/$s-$version.zip"
        if (Test-Path $zip) { Remove-Item $zip }
        Compress-Archive -Path "$plugin/skills/$s" -DestinationPath $zip
        Write-Host "Đã tạo $zip"
    }
}

foreach ($w in $warnings) { Write-Host "CẢNH BÁO: $w" -ForegroundColor Yellow }
if ($errors.Count) {
    foreach ($e in $errors) { Write-Host "LỖI: $e" -ForegroundColor Red }
    exit 1
}
Write-Host "OK – version $version sẵn sàng push." -ForegroundColor Green
