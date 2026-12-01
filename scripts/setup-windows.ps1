# Windows PowerShell 5.1+. Run under your normal Windows account.
param([string]$Project = (Join-Path ([Environment]::GetFolderPath('Desktop')) (([char[]](0x414,0x438,0x43F,0x43B,0x43E,0x43C,0x43A,0x430)) -join '')))
$ErrorActionPreference = 'Stop'
function Run($Program, [string[]]$Arguments) {
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed (exit $LASTEXITCODE)." }
}
function Install-PackageId($Id) {
    & winget list --source winget --exact --id $Id --accept-source-agreements --disable-interactivity | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Run winget @('install','--source','winget','--exact','--id',$Id,'--silent','--accept-package-agreements','--accept-source-agreements','--disable-interactivity')
    }
    $env:Path = ([Environment]::GetEnvironmentVariable('Path','Machine'),[Environment]::GetEnvironmentVariable('Path','User'),$env:Path -join ';')
}
$repo = 'https://github.com/saidaxmatovs2-boop/-.git'
Get-Command winget -ErrorAction Stop | Out-Null
foreach ($id in 'Git.Git','astral-sh.uv','OpenJS.NodeJS.LTS','OpenAI.Codex','DigitalScholar.Zotero','JASP.JASP') { Install-PackageId $id }
if (!(Test-Path -LiteralPath (Join-Path $Project '.git')) -and (Test-Path -LiteralPath $Project) -and (Get-ChildItem -LiteralPath $Project -Force | Select-Object -First 1)) {
    $Project = Join-Path $Project 'Diplomka-GitHub'
}
if (!(Test-Path -LiteralPath (Join-Path $Project '.git'))) { Run git @('clone',$repo,$Project) }
Set-Location -LiteralPath $Project
$origin = (git remote get-url origin)
if ($origin -notmatch '^(https://github\.com/|git@github\.com:)saidaxmatovs2-boop/-(\.git)?/?$') { throw 'Unexpected project origin. Project left intact.' }
if ((git branch --show-current) -ne 'main') { throw 'Switch to main when ready, then retry.' }
Run git @('pull','--ff-only','origin','main')
if (!(Test-Path '.venv\Scripts\python.exe')) { Run uv @('venv','--python','3.12','.venv') }
Run uv @('pip','install','--python','.venv\Scripts\python.exe','-r','requirements.txt')
Run '.\.venv\Scripts\python.exe' @('manage.py','check')
Run uv @('tool','run','--python','3.13','--from','serena-agent','serena','start-mcp-server','--help')
Run npx.cmd @('-y','gitnexus','analyze','--skip-agents-md')
Run npx.cmd @('-y','gitnexus','status')
Write-Host "Project ready: $Project"
Write-Host 'Starting Codex. Sign in or confirm project trust if prompted. Use /mcp to check the connections.'
Run codex @()
