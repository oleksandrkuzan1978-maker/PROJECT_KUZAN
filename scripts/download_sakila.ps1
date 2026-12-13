$ErrorActionPreference = "Stop"

$projectRoot = Split-Path $PSScriptRoot -Parent

$destination = Join-Path $projectRoot "docker/mysql"

$tempDirectory = Join-Path `
    ([System.IO.Path]::GetTempPath()) `
    ("sakila-" + [guid]::NewGuid().ToString())

$archive = Join-Path $tempDirectory "sakila.zip"

New-Item -ItemType Directory `
    -Path $destination `
    -Force | Out-Null

New-Item -ItemType Directory `
    -Path $tempDirectory | Out-Null

Write-Host "Downloading Sakila..."

Invoke-WebRequest `
    -Uri "https://downloads.mysql.com/docs/sakila-db.zip" `
    -OutFile $archive

Write-Host "Extracting Sakila..."

Expand-Archive `
    -Path $archive `
    -DestinationPath $tempDirectory

Copy-Item `
    -LiteralPath "$tempDirectory/sakila-db/sakila-schema.sql" `
    -Destination "$destination/01-schema.sql"

Copy-Item `
    -LiteralPath "$tempDirectory/sakila-db/sakila-data.sql" `
    -Destination "$destination/02-data.sql"

Write-Host "Sakila is ready."