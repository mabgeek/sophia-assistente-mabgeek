"""Testes das esteiras (pipelines) e ambientes blue/green.

Garantem o desenho de docs/pipelines.md: gatilhos por ambiente,
gate de deploy desligado por padrão, OIDC sem chave longa,
aprovação na troca de produção, trava de concorrência, scripts
válidos e documentação/wiki/GMUD referenciados. Sem rede e sem
segredo: tudo é leitura de arquivo do repositório.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
DEPLOY = ROOT / "deploy"

# Pipelines separadas front-end (Rebeca) x back-end (Dohko) para
# dev/tst/hml (decisão do Sr. Cléo, 2026-12-16); produção blue/green
# segue geral, com o Paulo.
DEPLOY_WORKFLOWS = [
    "deploy-frontend-development.yml",
    "deploy-frontend-test.yml",
    "deploy-frontend-homologation.yml",
    "deploy-backend-development.yml",
    "deploy-backend-test.yml",
    "deploy-backend-homologation.yml",
    "deploy-production.yml",
    "rollback-production.yml",
]

CI_WORKFLOWS = ["ci.yml", "ci-frontend.yml", "ci-backend.yml"]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def workflow_text(name: str) -> str:
    """Texto do workflow: fonte versionada em deploy/.

    A integração do time não tem permissão de workflows no GitHub
    (403 ao gravar .github/workflows/*), então os workflows novos
    vivem em deploy/github-actions-*.yml e um admin os copia para
    .github/workflows/ na ativação (docs/pipelines.md). Se a cópia
    ativa existir, ela precisa ser idêntica à fonte.
    """
    fonte = DEPLOY / f"github-actions-{name}"
    assert fonte.is_file(), fonte
    ativa = WORKFLOWS / name
    if ativa.is_file():
        assert read(ativa) == read(fonte), name
    return read(fonte)


def test_workflows_de_deploy_existem_e_tem_copia_em_deploy():
    for name in DEPLOY_WORKFLOWS + CI_WORKFLOWS:
        workflow_text(name)


def test_esteira_de_teste_sem_deploy():
    ci = read(WORKFLOWS / "ci.yml")
    assert "pull_request:" in ci
    assert "pytest" in ci
    assert "environment:" not in ci  # teste nunca implanta


def test_gatilhos_por_ambiente():
    for comp, caminho in (("frontend", "frontend/**"), ("backend", "src/**")):
        dev = workflow_text(f"deploy-{comp}-development.yml")
        assert "branches: [develop]" in dev
        assert f"environment: {comp}-development" in dev
        assert caminho in dev  # gatilho por caminho do componente

        hom = workflow_text(f"deploy-{comp}-homologation.yml")
        assert '"release/**"' in hom
        assert '"v*-rc*"' in hom
        assert f"environment: {comp}-homologation" in hom
        assert caminho in hom

        # tst preparado, só manual: sem QAs ainda, promoção dev -> hml.
        tst = workflow_text(f"deploy-{comp}-test.yml")
        assert "workflow_dispatch:" in tst
        assert "push:" not in tst
        assert f"environment: {comp}-test" in tst

    # As esteiras gerais de dev/hml foram substituídas pelas separadas.
    assert not (DEPLOY / "github-actions-deploy-development.yml").exists()
    assert not (DEPLOY / "github-actions-deploy-homologation.yml").exists()


def test_ci_separado_front_back():
    front = workflow_text("ci-frontend.yml")
    assert "frontend/**" in front
    assert "npm" in front
    assert "pytest" not in front
    assert "environment:" not in front

    back = workflow_text("ci-backend.yml")
    assert "src/**" in back
    assert "pytest" in back
    assert "environment:" not in back

    prod = workflow_text("deploy-production.yml")
    assert "branches: [main]" in prod
    assert "environment: production\n" in prod  # troca com aprovação
    assert "production-${{ needs.prepare.outputs.target_color }}" in prod


def test_gate_deploy_desligado_por_padrao():
    for name in DEPLOY_WORKFLOWS:
        texto = workflow_text(name)
        assert "SOPHIA_DEPLOY_ENABLED" in texto, name
        assert "needs.prepare.outputs.enabled == 'true'" in texto, name


def test_oidc_sem_chave_longa_e_permissoes_minimas():
    for name in DEPLOY_WORKFLOWS:
        texto = workflow_text(name)
        assert "aws-actions/configure-aws-credentials@v4" in texto, name
        assert "role-to-assume:" in texto, name
        assert "id-token: write" in texto, name
        assert "contents: read" in texto, name
        assert "AWS_ACCESS_KEY_ID" not in texto, name
        assert "AWS_SECRET_ACCESS_KEY" not in texto, name
        # Deploy chega via SSM, sem SSH.
        assert "aws ssm send-command" in texto, name
        assert "ssh " not in texto.lower(), name


def test_producao_blue_green_segura():
    prod = workflow_text("deploy-production.yml")
    # Nunca dois deploys de produção ao mesmo tempo.
    assert "group: sophia-production" in prod
    assert "cancel-in-progress: false" in prod
    # Deploy só na cor inativa; tag rc recusada em produção.
    assert "SOPHIA_PRODUCTION_ACTIVE_COLOR" in prod
    assert "SOPHIA_PRODUCTION_TARGET_COLOR" in prod
    assert "'-rc'" in prod
    # Troca só depois do deploy na cor inativa (smoke) e da aprovação.
    assert "needs: [prepare, deploy-inactive]" in prod
    assert "switch-production.sh" in prod

    rollback = workflow_text("rollback-production.yml")
    assert "workflow_dispatch:" in rollback
    assert "group: sophia-production" in rollback
    assert "environment: production" in rollback
    assert "switch-production.sh" in rollback


def test_scripts_de_deploy_validos_e_seguros():
    scripts = [
        DEPLOY / "pipelines" / "deploy-environment.sh",
        DEPLOY / "pipelines" / "switch-production.sh",
        DEPLOY / "pipelines" / "smoke-test.sh",
    ]
    for script in scripts:
        assert script.is_file(), script
        subprocess.run(["bash", "-n", str(script)], check=True)

    deploy = read(scripts[0])
    for ambiente in (
        "frontend-development", "frontend-test", "frontend-homologation",
        "backend-development", "backend-test", "backend-homologation",
        "production-blue", "production-green",
    ):
        assert ambiente in deploy
    # Cor inativa nunca roda o bot; versão registrada.
    assert "stop bot" in deploy
    assert ".deployed-version" in deploy
    assert "flock" in deploy

    switch = read(scripts[1])
    assert "reverse_proxy 127.0.0.1:" in switch
    assert "production-active-color" in switch
    # Falha na troca restaura a cor anterior.
    assert "rollback_switch" in switch

    override = read(DEPLOY / "pipelines" / "docker-compose.environment.yml")
    assert "127.0.0.1:${SOPHIA_PANEL_HOST_PORT" in override
    assert "SOPHIA_MONGODB_VOLUME" in override


def test_documentacao_wiki_e_gmud():
    pipelines = read(ROOT / "docs" / "pipelines.md")
    for termo in (
        "blue",
        "green",
        "homologação",
        "SOPHIA_DEPLOY_ENABLED",
        "GMUD",
        "docs/gmud/gmud-esteiras-sophia.md",
        "1797428257626719",  # pedido do GMUD ao Paulo no Slack
        "Sem GMUD aprovado, não ativar deploy real em",
        "frontend-development",
        "backend-homologation",
        "Rebeca",
        "dev -> hml",
    ):
        assert termo in pipelines, termo

    wiki = ROOT / "docs" / "wiki" / "Pipelines-e-ambientes.md"
    assert wiki.is_file()
    assert "GMUD" in read(wiki)
    assert "Pipelines-e-ambientes.md" in read(ROOT / "docs" / "wiki" / "Home.md")
    assert "Pipelines-e-ambientes.md" in read(ROOT / "docs" / "wiki" / "_Sidebar.md")
    assert "pipelines.md" in read(ROOT / "docs" / "README.md")
    assert "pipelines.md" in read(ROOT / "docs" / "ci-cd.md")
