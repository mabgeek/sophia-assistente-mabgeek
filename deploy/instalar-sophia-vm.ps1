<#
.SYNOPSIS
    Recria a VM da Sophia do zero no Windows, sem precisar entender de infra.

.DESCRIPTION
    Script para o Sr. Cle'o executar no PowerShell:
      powershell -ExecutionPolicy Bypass -File .\instalar-sophia-vm.ps1

    O que ele faz, sozinho:
      1. Cria (ou reutiliza) a pasta C:\sophia-vm2 e escreve o Vagrantfile
         (Ubuntu 22.04, imagem ubuntu/jammy64, 4 GB de RAM, 4 CPUs,
         porta 8000 para o painel). A imagem anterior (bento/ubuntu-24.04)
         travou no kernel nesta maquina, por isso a troca.
      2. Se ja existir uma VM nesta pasta (a quebrada), destroi so ela
         (vagrant destroy -f) e sobe a VM nova (sophia-mabgeek2) limpa.
      3. Dentro da VM: instala o Docker e baixa a Sophia (branch develop).
      4. Pede os segredos do Discord de forma oculta (nada aparece na tela)
         e grava o .env dentro da VM. O segredo de sessao e' gerado sozinho.
      5. Sobe bot + painel + bancos com docker compose e mostra o estado.

    A VM antiga original (fora desta pasta) NAO e' apagada: ela fica de
    reserva ate' a nova funcionar.
    Se qualquer passo der erro, o script para e explica o que fazer.
#>

$ErrorActionPreference = 'Stop'

$PastaVm   = 'C:\sophia-vm2'
$RepoUrl   = 'https://github.com/mabgeek/sophia-assistente-mabgeek.git'
$PastaRepo = '/home/vagrant/sophia-assistente-mabgeek'

function Escrever-Passo {
    param([string]$Texto)
    Write-Host ''
    Write-Host "==> $Texto" -ForegroundColor Cyan
}

function Executar {
    # Roda um comando externo e para o script se ele falhar.
    param(
        [string]$Descricao,
        [scriptblock]$Comando
    )
    & $Comando
    if ($LASTEXITCODE -ne 0) {
        throw "Falhou: $Descricao (codigo $LASTEXITCODE)."
    }
}

function Aguardar-Ssh {
    # Espera a VM responder pelo SSH (a VM pode ter subido, mas o SSH
    # ainda estar ligando). Tenta por ate' 5 minutos.
    $limite = (Get-Date).AddMinutes(5)
    $tentativa = 0
    while ($true) {
        $tentativa++
        $anterior = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            $saida = & vagrant ssh -c 'echo ok' 2>&1 | Out-String
            $codigo = $LASTEXITCODE
        }
        catch {
            $saida = ''
            $codigo = 1
        }
        finally {
            $ErrorActionPreference = $anterior
        }
        if ($codigo -eq 0 -and $saida -match 'ok') {
            if ($tentativa -gt 1) {
                Write-Host 'A VM respondeu. Continuando...'
            }
            return
        }
        if ((Get-Date) -ge $limite) {
            throw 'A VM nao respondeu pelo SSH em 5 minutos. Mande um print desta janela para a equipe.'
        }
        Write-Host "Aguardando a VM responder (tentativa $tentativa)... pode demorar um pouco."
        Start-Sleep -Seconds 10
    }
}

function Executar-Remoto {
    # Roda um comando dentro da VM: espera o SSH, mostra toda a saida
    # na tela (para diagnostico) e, se pedido, tenta de novo uma vez.
    param(
        [string]$Descricao,
        [string]$ComandoRemoto,
        [int]$Tentativas = 1
    )
    $codigo = 1
    for ($i = 1; $i -le $Tentativas; $i++) {
        Aguardar-Ssh
        Write-Host "--- Saida de dentro da VM ($Descricao) ---"
        $anterior = $ErrorActionPreference
        $ErrorActionPreference = 'Continue'
        try {
            & vagrant ssh -c $ComandoRemoto
            $codigo = $LASTEXITCODE
        }
        catch {
            Write-Host $_.Exception.Message
            $codigo = 1
        }
        finally {
            $ErrorActionPreference = $anterior
        }
        Write-Host "--- Fim da saida (codigo $codigo) ---"
        if ($codigo -eq 0) {
            return
        }
        if ($i -lt $Tentativas) {
            Write-Host 'Nao deu certo desta vez. Vou esperar um pouco e tentar de novo...'
            Start-Sleep -Seconds 15
        }
    }
    throw "Falhou: $Descricao (codigo $codigo). A saida acima, de dentro da VM, mostra o motivo."
}

function Ler-Segredo {
    # Le um valor sem mostrar nada na tela e devolve o texto.
    param([string]$Pergunta)
    $seguro = Read-Host $Pergunta -AsSecureString
    $ponteiro = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($seguro)
    try {
        $texto = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ponteiro)
    }
    finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ponteiro)
    }
    if ([string]::IsNullOrWhiteSpace($texto)) {
        throw 'Valor vazio. Rode o script de novo e cole o valor pedido.'
    }
    return $texto.Trim()
}

try {
    Write-Host '============================================================' -ForegroundColor Green
    Write-Host '  Instalacao automatica da VM nova da Sophia (MabGeek)'      -ForegroundColor Green
    Write-Host '  A VM antiga nao sera apagada. Pode demorar alguns'         -ForegroundColor Green
    Write-Host '  minutos na primeira vez. Nao feche esta janela.'           -ForegroundColor Green
    Write-Host '============================================================' -ForegroundColor Green

    # --- Pre-requisitos -----------------------------------------------------
    if (-not (Get-Command vagrant -ErrorAction SilentlyContinue)) {
        throw 'O Vagrant nao foi encontrado neste computador. Avise a equipe antes de continuar.'
    }

    # --- 1. Pasta e Vagrantfile --------------------------------------------
    Escrever-Passo "Preparando a pasta $PastaVm"
    if (-not (Test-Path $PastaVm)) {
        New-Item -ItemType Directory -Path $PastaVm | Out-Null
    }
    Set-Location $PastaVm

    $vagrantfile = @'
Vagrant.configure("2") do |config|
  config.vm.box = "ubuntu/jammy64"
  config.vm.hostname = "sophia-mabgeek2"
  config.vm.boot_timeout = 600
  config.vm.network "forwarded_port", guest: 8000, host: 8000
  config.vm.provider "virtualbox" do |vb|
    vb.name = "sophia-mabgeek2"
    vb.memory = "4096"
    vb.cpus = 4
  end
end
'@
    # UTF-8 sem BOM, para o Vagrant ler sem problema.
    [IO.File]::WriteAllText(
        (Join-Path $PastaVm 'Vagrantfile'),
        $vagrantfile,
        (New-Object Text.UTF8Encoding($false))
    )
    Write-Host 'Pasta e configuracao prontas (Ubuntu 22.04, 4 GB de RAM, 4 CPUs, porta 8000).'

    # --- 2. Remover a VM quebrada desta pasta, se existir -------------------
    # So a VM desta pasta (C:\sophia-vm2) e' destruida, para recriar limpa
    # com a nova imagem. A VM antiga original, em outra pasta, nao e' tocada.
    if (Test-Path (Join-Path $PastaVm '.vagrant')) {
        Escrever-Passo 'Removendo a VM anterior desta pasta (a que travou), para recriar limpa...'
        Write-Host 'A VM antiga original nao sera apagada; so a desta pasta.'
        Executar 'remover a VM anterior (vagrant destroy -f)' { vagrant destroy -f }
        Write-Host 'VM anterior removida.'
    }

    # --- 3. Subir a VM ------------------------------------------------------
    Escrever-Passo 'Subindo a VM nova (a primeira vez demora, esta baixando o Ubuntu)...'
    Executar 'subir a VM (vagrant up)' { vagrant up }
    Write-Host 'VM no ar.'

    # --- 4. Docker + codigo da Sophia dentro da VM --------------------------
    Escrever-Passo 'Instalando o Docker dentro da VM...'
    $cmdDocker = 'set -e; ' +
                 'if ! command -v curl >/dev/null 2>&1 || ! command -v git >/dev/null 2>&1; then sudo apt-get update; sudo apt-get install -y curl git ca-certificates; fi; ' +
                 'if ! command -v docker >/dev/null 2>&1; then curl -fsSL https://get.docker.com -o /tmp/get-docker.sh; sudo sh /tmp/get-docker.sh; fi; ' +
                 'sudo usermod -aG docker $USER; sudo systemctl enable --now docker; ' +
                 'docker --version; docker compose version'
    Executar-Remoto 'instalar o Docker' $cmdDocker -Tentativas 2

    Escrever-Passo 'Baixando o codigo da Sophia (branch develop)...'
    $cmdClone = 'set -e; ' +
                "if [ -d $PastaRepo/.git ]; then cd $PastaRepo; git fetch origin; git checkout develop; git pull --ff-only; " +
                "else git clone --branch develop $RepoUrl $PastaRepo; cd $PastaRepo; fi; " +
                'cp .env.example .env'
    Executar-Remoto 'baixar o codigo da Sophia' $cmdClone

    # --- 5. Segredos (ocultos) e .env ---------------------------------------
    Escrever-Passo 'Agora os dados do Discord. Cole cada um e aperte Enter.'
    Write-Host 'Nada aparece na tela enquanto o senhor cola: e assim mesmo, por seguranca.'
    Write-Host 'Onde achar: discord.com/developers/applications -> aplicacao Sophia.'
    Write-Host '  - Token do bot: menu "Bot" -> "Redefinir token" (ou copiar o atual).'
    Write-Host '  - Client ID e Client Secret: menu "OAuth2".'
    Write-Host ''

    $botToken     = Ler-Segredo 'Cole o TOKEN do bot da Sophia e aperte Enter'
    $clientId     = Ler-Segredo 'Cole o CLIENT ID e aperte Enter'
    $clientSecret = Ler-Segredo 'Cole o CLIENT SECRET e aperte Enter'

    if ($clientId -notmatch '^\d+$') {
        throw 'O Client ID deve ter so numeros. Confira se colou o valor certo e rode o script de novo.'
    }
    foreach ($valor in @($botToken, $clientSecret)) {
        if ($valor -match '[\s#"$]') {
            throw 'Um dos valores colados tem espaco ou caractere estranho. Rode o script de novo e cole so o valor, sem aspas.'
        }
    }

    # Segredo de sessao do painel: gerado automaticamente, ninguem precisa inventar.
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    $sessionSecret = -join ($bytes | ForEach-Object { $_.ToString('x2') })

    # Le o modelo .env.example de dentro da VM e preenche so as linhas dos segredos.
    Escrever-Passo 'Gravando a configuracao dentro da VM (sem mostrar os valores)...'
    Aguardar-Ssh
    $modelo = & vagrant ssh -c "cat $PastaRepo/.env.example"
    if ($LASTEXITCODE -ne 0) {
        Write-Host '--- Saida de dentro da VM (ler .env.example) ---'
        Write-Host ($modelo | Out-String)
        throw 'Nao consegui ler o modelo de configuracao (.env.example) dentro da VM.'
    }

    $valores = [ordered]@{
        'DISCORD_BOT_TOKEN'     = $botToken
        'DISCORD_CLIENT_ID'     = $clientId
        'DISCORD_CLIENT_SECRET' = $clientSecret
        'SOPHIA_SESSION_SECRET' = $sessionSecret
    }

    $linhas = @()
    $preenchidas = @{}
    foreach ($linha in $modelo) {
        $texto = ($linha -replace "`r$", '')
        if ($texto -match '^\s*([A-Z_][A-Z0-9_]*)\s*=') {
            $chave = $Matches[1]
            if ($valores.Contains($chave)) {
                $linhas += "$chave=$($valores[$chave])"
                $preenchidas[$chave] = $true
                continue
            }
        }
        $linhas += $texto
    }
    foreach ($chave in $valores.Keys) {
        if (-not $preenchidas.ContainsKey($chave)) {
            $linhas += "$chave=$($valores[$chave])"
        }
    }
    $conteudoEnv = ($linhas -join "`n") + "`n"

    # Arquivo temporario so para transferir; apagado logo em seguida.
    $arquivoTemp = Join-Path $env:TEMP ("sophia-env-" + [Guid]::NewGuid().ToString('N') + '.tmp')
    try {
        [IO.File]::WriteAllText($arquivoTemp, $conteudoEnv, (New-Object Text.UTF8Encoding($false)))
        Aguardar-Ssh
        Executar 'enviar a configuracao para a VM' { vagrant upload $arquivoTemp "$PastaRepo/.env" }
        Executar-Remoto 'proteger o arquivo de configuracao' "chmod 600 $PastaRepo/.env"
    }
    finally {
        if (Test-Path $arquivoTemp) { Remove-Item $arquivoTemp -Force }
        $conteudoEnv = $null
        $botToken = $null
        $clientSecret = $null
        $sessionSecret = $null
    }
    Write-Host 'Configuracao gravada. Nunca mande print desse arquivo (.env).'

    # --- 6. Subir a Sophia ---------------------------------------------------
    Escrever-Passo 'Subindo a Sophia (bot + painel + bancos). Pode demorar alguns minutos...'
    Executar-Remoto 'subir os containers (docker compose up)' "cd $PastaRepo && docker compose up -d --build"

    Start-Sleep -Seconds 15

    try {
        Aguardar-Ssh
        Escrever-Passo 'Estado dos containers:'
        vagrant ssh -c "cd $PastaRepo && docker compose ps"

        Aguardar-Ssh
        Escrever-Passo 'Ultimas linhas do bot:'
        vagrant ssh -c "cd $PastaRepo && docker compose logs bot --tail 50"
    }
    catch {
        Write-Host 'Nao consegui mostrar o estado final, mas os containers ja foram iniciados.'
    }

    Write-Host ''
    Write-Host '============================================================' -ForegroundColor Green
    Write-Host '  Pronto! Agora e so testar:'                                -ForegroundColor Green
    Write-Host '   1. No Discord, mande !ping para a Sophia.'                 -ForegroundColor Green
    Write-Host '   2. No navegador, abra http://localhost:8000'              -ForegroundColor Green
    Write-Host '  Se algo nao responder, mande um print DESTA janela'        -ForegroundColor Green
    Write-Host '  (nunca do arquivo .env) para a equipe.'                    -ForegroundColor Green
    Write-Host '============================================================' -ForegroundColor Green
}
catch {
    Write-Host ''
    Write-Host '============================================================' -ForegroundColor Red
    Write-Host '  Algo deu errado e o script parou aqui:'                    -ForegroundColor Red
    Write-Host "  $($_.Exception.Message)"                                   -ForegroundColor Red
    Write-Host ''
    Write-Host '  Nao tente os passos seguintes. Mande um print desta'       -ForegroundColor Red
    Write-Host '  janela para a equipe (nunca do arquivo .env) que a'       -ForegroundColor Red
    Write-Host '  gente resolve junto. A VM antiga continua intacta.'       -ForegroundColor Red
    Write-Host '============================================================' -ForegroundColor Red
    exit 1
}
finally {
    Write-Host ''
    Read-Host 'Aperte Enter para fechar'
}
