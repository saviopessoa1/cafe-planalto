#Requires -RunAsAdministrator

$ErrorActionPreference = "Stop"

Write-Host "CAFE PLANALTO - INTEGRACAO WINDOWS" -ForegroundColor Cyan

# Identificar automaticamente o IP do WSL
$saida = wsl.exe -- ip -4 -o addr show eth0

if ($saida -match 'inet\s+(\d+\.\d+\.\d+\.\d+)/') {
    $ipWSL = $Matches[1]
} else {
    throw "Nao foi possivel identificar o IP do WSL."
}

$adaptador = Get-NetAdapter |
    Where-Object {
        $_.Name -like "vEthernet*WSL*" -and
        $_.Status -eq "Up"
    } |
    Select-Object -First 1

if (-not $adaptador) {
    throw "Adaptador WSL nao encontrado."
}

Write-Host "IP do WSL: $ipWSL"

# Atualizar a rota do laboratorio
Get-NetRoute `
    -DestinationPrefix "172.20.10.0/24" `
    -InterfaceIndex $adaptador.ifIndex `
    -ErrorAction SilentlyContinue |
    Remove-NetRoute -Confirm:$false

New-NetRoute `
    -DestinationPrefix "172.20.10.0/24" `
    -InterfaceIndex $adaptador.ifIndex `
    -NextHop $ipWSL `
    -PolicyStore ActiveStore | Out-Null

# Atualizar somente a regra DNS do laboratorio
Get-DnsClientNrptRule |
    Where-Object { $_.DisplayName -eq "Cafe Planalto" } |
    ForEach-Object {
        Remove-DnsClientNrptRule `
            -Name $_.Name -Force
    }

Add-DnsClientNrptRule `
    -Namespace ".cafeplanalto.lab" `
    -NameServers "172.20.10.10" `
    -DisplayName "Cafe Planalto"

Clear-DnsClientCache

Write-Host ""
Write-Host "Testando DNS..." -ForegroundColor Cyan

Resolve-DnsName loja.cafeplanalto.lab -Type A

Write-Host "Testando servidor web..." -ForegroundColor Cyan

Test-NetConnection 172.20.10.20 -Port 80

Write-Host ""
Write-Host "Configuracao concluida!" -ForegroundColor Green

Start-Process "http://loja.cafeplanalto.lab"
