# Manda um roteiro de luz ao servico da ASUS (placa-mae, memorias e fita). Uso: asus.ps1 arquivo.xml
param([string]$arquivo)
$ErrorActionPreference='Stop'
$m=New-Object -ComObject 'AsRogAuraService.ServiceMediator.1'
$xml=[IO.File]::ReadAllText($arquivo)
[void]$m.GetType().InvokeMember('SetScript',[Reflection.BindingFlags]::SetProperty,$null,$m,@($xml,0))
[Console]::WriteLine('@@ aplicado')
