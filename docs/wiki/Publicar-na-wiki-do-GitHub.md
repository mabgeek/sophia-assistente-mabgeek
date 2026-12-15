# Publicar na wiki do GitHub

Estas páginas vivem versionadas em `docs/wiki/` no repositório. A aba
**Wiki** do GitHub é um repositório Git separado
(`sophia-assistente-mabgeek.wiki.git`) e não é acessível pela integração
atual — por isso a publicação é um passo manual, uma vez, e depois
sincronizável.

## Opção A — pela interface web (mais simples)

1. No GitHub, abra o repositório → aba **Wiki** → **Create the first page**
   (se a aba não aparecer: Settings → Features → marque **Wikis**;
   precisa ser administrador).
2. Crie a página **Home** colando o conteúdo de `docs/wiki/Home.md`.
3. Repita para cada arquivo de `docs/wiki/`, usando o nome do arquivo
   sem `.md` como título da página (ex.: `Arquitetura-DAS`).
4. Os links entre páginas da wiki já estão no formato certo
   (`[texto](Nome-da-Pagina)`); os links para `docs/` apontam para o
   repositório e continuam funcionando.

## Opção B — pelo Git da wiki

```bash
git clone https://github.com/mabgeek/sophia-assistente-mabgeek.wiki.git
cp docs/wiki/*.md sophia-assistente-mabgeek.wiki/
cd sophia-assistente-mabgeek.wiki
git add . && git commit -m "docs: wiki da Sophia" && git push
```

(Exige que a primeira página já tenha sido criada pela web e acesso de
escrita à wiki.)

## Manutenção

- A **fonte da verdade** é `docs/wiki/` no repositório: altere aqui, via
  PR aprovado, e republica na aba Wiki (copiar de novo ou `git push` no
  repositório da wiki).
- Não edite só na aba Wiki, senão as duas cópias divergem.
