# Artefatos por sprints — especificação técnica do front-end

Documento oficial Word da especificação técnica do front-end da Sophia,
organizado por sprints (0–6), arquivado conforme
[`docs/arquivamento-artefatos.md`](../../arquivamento-artefatos.md).

- **Arquivo:** `especificacao-tecnica-frontend-sophia.docx` (SPEC-FE-2026-001, v1.0.0)
- **Armazenamento:** o conector de push aceita apenas UTF-8, então o binário
  `.docx` é versionado em base64 em
  `especificacao-tecnica-frontend-sophia.docx.b64` (mesmo precedente dos
  invólucros de arte em `docs/artefatos/`).
- **Reconstruir:** `base64 -d especificacao-tecnica-frontend-sophia.docx.b64 > especificacao-tecnica-frontend-sophia.docx`
- **SHA-256 do .docx:** `4f41e7130d25a0d2bbfeadcda84ad2436457c1d29fdaf01b787e6d7bedfa92bb`
- **Conferir:** `sha256sum especificacao-tecnica-frontend-sophia.docx`
- **Fonte canônica de texto:** `docs/arquivamento-artefatos.md` +
  `docs/templates/especificacao-tecnica-frontend.md` (PR nº 84).
- **Pendente infra (Paulo):** publicar o `.docx` binário como asset de
  GitHub Release/bucket de artefatos e registrar a URL no manifesto.
