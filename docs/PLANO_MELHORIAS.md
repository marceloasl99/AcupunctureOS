# Plano de Melhorias — AcuOS

> Arquivo de acompanhamento vivo. Cada etapa concluída, validada ou pendente é registrada aqui com data, arquivos alterados e resultado dos testes.

**Início:** 2026-12-22
**Base:** `v1.30.32` (commit `08c947e` — sincronizado com `github.com/marceloasl99/AcupunctureOS`)
**Ambiente:** Docker Compose (`/opt/acuos`) — `web` (gunicorn), `worker` (django-q2), `db` (PostgreSQL 16)

---

## Legenda de status
- `[ ]` Pendente
- `[~]` Em andamento
- `[x]` Concluído e validado
- `[!]` Bloqueado / requer decisão ou migração planejada

---

## Fase 1 — Bugs críticos e segurança (sem migração de banco)

- [x] **1.1** Corrigir typo `appointment.paciente` → `appointment.patient` em `financeiro/cobrancas.py` (`gerar_link`).
- [x] **1.2** Corrigir `AppointmentForm` em `agenda/views.py`:
  - Validar conflito de horário (`overlap`) apenas quando `status` está em `STATUS_ATIVOS` (permitir cancelar/concluir/faltar/remarcar).
  - Restringir pacotes ao paciente selecionado e validar consistência `pacote.patient_id == patient.id` em `clean()`.
- [x] **1.3** Corrigir `fiscal/views.py`:
  - `fiscal_config`: permitir limpar campos opcionais (ex.: chave PIX, TLS SMTP), mantendo apenas a senha SMTP inalterada quando enviada em branco.
  - `doc_emitir`: impedir emissão duplicada de documento fiscal ativo (não cancelado) para a mesma `Transaction`.
- [x] **1.4** Reduzir exposição de texto clínico em `AIRun.input_resumo` (`ia/services.py`): gravar metadados resumidos (tamanho/chaves) em vez dos primeiros 500 caracteres crus do prompt.
- [x] **1.5** Limpar duplicação de `AUTH_PASSWORD_VALIDATORS` e parsing de `ALLOWED_HOSTS` em `config/settings.py`.

---

## Fase 2 — UX e navegação Desktop/Mobile

- [x] **2.1** `templates/base.html`:
  - Destacar item ativo (`.nav-link.active`) no menu lateral desktop.
  - Adicionar botão/menu **"Mais"** na barra inferior mobile (`mob-nav`) com acesso a Fiscal, Estoque, Custos e Ajuda.
  - Pausar polling de 3s (`processamento_status`) quando a aba estiver oculta (`document.hidden`) e atualizar imediatamente ao voltar.

---

## Fase 3 — Sincronização de documentação

- [x] **3.1** Atualizar `templates/core/ajuda.html`:
  - Financeiro: 5 abas (incluindo Planos).
  - Ajustes: 7 abas (incluindo 💳 Pagamentos).
  - Backup: histórico paginado (20/pág.), totais e limpeza +30d.
  - Pagamentos: link automático via API já implementado (v1.30.21) — remover menção antiga de "está no roadmap".
  - Pacotes: alinhar texto com baixa manual no modal Finalizar (v1.30.26).
  - WhatsApp Cloud API: reforçar alerta de segurança para expor **somente** `/comunicacao/webhook/` no túnel HTTPS.
- [x] **3.2** Atualizar `docs/LGPD.md` para v1.1 (criptografia Fernet em repouso, `ACUOS_DADOS_KEY`, índice cego, `BACKUP_SENHA` AES-256, Meta WhatsApp Cloud API, gateways Asaas/MP/Stripe, NVIDIA NIM).
- [x] **3.3** Atualizar `docs/ARQUITETURA.md` (`telefone_idx` / `remetente_idx` em vez de `*_hash`).

---

## Fase 4 — Features rápidas de alto valor (sem migração de banco)

- [x] **4.1** **Exportação CSV contábil** (Livro Caixa e Balancete) em `fiscal/views.py` + `fiscal/urls.py` + `templates/fiscal/contabil.html`, mais modo imprimível (`@media print`).
- [x] **4.2** **Exportação LGPD (art. 18)** na ficha do paciente (`pacientes/views.py` + `pacientes/urls.py` + `templates/pacientes/detail.html`): download JSON completo dos dados do titular.

---

## Fase 5 — Evoluções estruturais e novas features

- [x] Criptografar `AIRun.output` (`prontuario/migrations/0008_airun_output_encrypted.py` — registros existentes migrados e validados como `gAAAAAB...` no PostgreSQL e `dict` descriptografado na aplicação).
- [x] Remover `unique=True` de `Patient.telefone_idx` (`pacientes/migrations/0007_telefone_nonunique_and_anexo.py` — permite familiares compartilhando o mesmo WhatsApp).
- [x] Agrupamento de séries recorrentes (`Appointment.serie_id` em `agenda/migrations/0004_serie_id_and_lista_espera.py` + botão **Cancelar futuras da série** na edição).
- [x] Paginação em `pacientes` (`25/pág.`) e `fiscal` (`docs` `25/pág.`, `elegiveis` `20/pág.`).
- [x] Cache leve (`45s` via `LocMemCache`) e log de exceções em `core/context_processors.py` (`sidebar_stats`).
- [x] Servir Bootstrap 5.3.3 e HTMX 1.9.12 localmente em `static/vendor/` (zero CDN externo em `base.html` e `login.html`).
- [x] **2FA (TOTP RFC 6238)** no login + códigos de recuperação SHA-256 + **rate limit** (5 falhas / 15 min → HTTP 429) sem dependências extras (`core/auth_security.py`, `/seguranca/`, `/2fa/verificar/`).
- [x] **Webhook de confirmação de pagamento** (Asaas / Mercado Pago / Stripe) em `/financeiro/webhook/<gateway>/` (`financeiro/webhooks.py` — bloqueia com 403 sem segredo; baixa automática + taxa real).
- [x] **Regras determinísticas de contraindicação MTC** (`prontuario/contraindicacoes.py` — gestação, marcapasso/eletro, anticoagulante/sangria; exige checkbox de revisão clínica em `plan_approve`).
- [x] **Mapa corporal / auriculoterapia interativo (SVG)** (`templates/prontuario/_mapa_pontos.html` integrado em `atendimento.html`, com lateralidade).
- [x] **Anexos clínicos criptografados** (`AnexoClinico` + Fernet em `MEDIA_ROOT/anexos_cifrados/` + checagem de consentimento `foto_lingua` na ficha do paciente).
- [x] **Lista de espera e encaixe** (`ListaEspera` em `/agenda/lista-espera/` + botão `⏳ Espera` na Agenda).
- [x] **Orientações pós-sessão em PDF** (`prontuario/orientacoes_pdf.py` + botão `📄 PDF` por sessão na ficha).
- [!] **NFS-e Nacional via API** (`fiscal/nfse_api.py` + rota `/fiscal/<pk>/simular-dps/`): adaptador DPS e validador `.pfx` prontos em modo **simulação local**; transmissão oficial mTLS depende do certificado **e-CNPJ A1** real e credenciamento gov.br/nfse.
- [x] **Painel de indicadores (BI)** (`/financeiro/indicadores/` — no-show, faltas por dia da semana, receita líquida, margem operacional, retenção, ticket médio e LTV).
- [x] **Pré-anamnese com link temporário assinado (24h)** (`prontuario/pre_anamnese.py`, botão `🔗 Pré-anamnese` na ficha, `/prontuario/pre/<token>/` grava anamnese rascunho + checklist de segurança + `Consent` LGPD).

---

## Como testar localmente (sem enviar ao GitHub)

Acesse `http://<seu-ip-local-ou-wireguard>:8000`:

1. **Segurança / 2FA:** menu lateral → **🔐 Segurança / 2FA** (`/seguranca/`). Configure com app autenticador e guarde os 8 códigos de recuperação. (Login tem rate limit de 5 falhas / 15 min.)
2. **Lista de espera & séries:** **Agenda** → botão **⏳ Espera** (`/agenda/lista-espera/`). Ao criar uma série semanal e editar um agendamento futuro, aparece o card **Cancelar futuras da série**.
3. **Mapa corporal SVG:** abra qualquer paciente → **Atender** → botão **🗺️ Mapa de pontos / auriculoterapia (SVG)** e clique nos pontos.
4. **Contraindicações MTC:** em um plano de tratamento (`/prontuario/plano/<id>/`) de paciente gestante/marcapasso/anticoagulante, veja o banner determinístico e o checkbox obrigatório antes de aprovar.
5. **Anexos criptografados, Pré-anamnese 24h e PDF pós-sessão:** na ficha do paciente → card **📎 Anexos clínicos criptografados**, botão **🔗 Pré-anamnese** (abre link assinado testável em aba anônima) e botão **📄 PDF** em cada evolução.
6. **Indicadores (BI):** **Financeiro → 📈 Indicadores** (`/financeiro/indicadores/`).
7. **Webhook de pagamento (teste local):** configure `ASAAS_WEBHOOK_TOKEN` em `core.Setting` e faça POST em `/financeiro/webhook/asaas/` com header `asaas-access-token`. Sem token retorna **403**.
8. **NFS-e DPS (simulação local):** `/fiscal/<id_nfse>/simular-dps/` retorna o JSON DPS em `modo: "simulacao"`.
9. **CSV contábil & LGPD:** **Fiscal → Resumo contábil** (`⬇ CSV Livro`, `⬇ CSV Balancete`, `🖨️ Imprimir`) e ficha do paciente (`⬇ LGPD`).

---

## Diário de execução

| Data/Hora (UTC) | Etapa | O que foi feito | Status / Validação |
|---|---|---|---|
| 2026-12-22 20:45 | Planejamento | Auditoria da documentação (`README.md`, `ARQUITETURA.md`, `CHANGELOG.md`, `LGPD.md`, `ajuda.html`) e do código principal; criação deste arquivo de registro. | `[x]` Criado |
| 2026-12-22 20:46 | Fase 1 (1.1–1.5) | Corrigidos `cobrancas.py` (`appointment.patient`), `agenda/views.py` (filtro/validação de pacote + overlap só para status ativos), `fiscal/views.py` (limpeza seletiva em `fiscal_config` + trava anti-duplicação em `doc_emitir`), `ia/services.py` (`input_resumo` sem texto clínico) e `config/settings.py` (duplicação removida). | `[x]` Validado |
| 2026-12-22 20:47 | Fase 2 (2.1) | `templates/base.html`: classe `.active` na sidebar desktop, menu **"Mais"** no `mob-nav` mobile (Fiscal, Estoque, Ajustes, Ajuda, Sair) e pause de polling quando `document.hidden`. | `[x]` Validado |
| 2026-12-22 20:47 | Fase 3 (3.1–3.3) | Sincronizados `templates/core/ajuda.html`, `docs/LGPD.md` (v1.1) e `docs/ARQUITETURA.md` (`*_idx`). | `[x]` Validado |
| 2026-12-22 20:48 | Fase 4 (4.1–4.2) | Criados exportação CSV contábil (`fiscal_contabil_csv`, UTF-8 BOM + `;`) com `@media print` em `contabil.html` e exportação JSON LGPD (`patient_export_lgpd`) com botão `⬇ LGPD` na ficha do paciente. | `[x]` Validado |
| 2026-12-22 20:49 | Deploy & Testes | `docker compose up -d --build web worker`; `manage.py check` (0 issues); smoke tests autenticados: todas as 9 rotas principais + `fiscal_contabil_csv` (livro/balancete) + `patient_detail` + `patient_export_lgpd` retornaram HTTP 200; `gerar_link` e `_resumo_input_sem_dados_sensiveis` validados. | `[x]` Concluído |
| 2026-12-22 20:52 | Fase 5A | Assets locais (`static/vendor/`: Bootstrap 5.3.3 + HTMX 1.9.12), cache 45s no `sidebar_stats`, migrations `agenda.0004_serie_id_and_lista_espera`, `pacientes.0007_telefone_nonunique_and_anexo` e `prontuario.0008_airun_output_encrypted` (dados existentes cifrados com Fernet). | `[x]` Validado |
| 2026-12-22 20:55 | Fase 5B | 2FA TOTP RFC 6238 + códigos de recuperação + rate limit de login (`core/auth_security.py`, `/seguranca/`, `/2fa/verificar/`), webhook de pagamento (`/financeiro/webhook/<gateway>/`), BI (`/financeiro/indicadores/`), séries recorrentes (`cancelar_serie`), lista de espera (`/agenda/lista-espera/`), paginação em `pacientes` e `fiscal`. Fix `SyntaxWarning` `\d\e` em `agenda/views.py`. | `[x]` Validado |
| 2026-12-22 20:58 | Fase 5C | Contraindicações MTC determinísticas (`prontuario/contraindicacoes.py` + trava em `plan_approve`), mapa SVG corporal/auricular (`_mapa_pontos.html`), anexos clínicos cifrados (`AnexoClinico`), orientações pós-sessão PDF (`orientacoes_pdf.py`), pré-anamnese 24h assinada (`pre_anamnese.py`) e adaptador NFS-e DPS em modo simulação (`fiscal/nfse_api.py`). | `[x]` Validado |
| 2026-12-22 21:00 | Deploy & Testes Fase 5 | Rebuild `web`/`worker`; `migrate --noinput` OK; `makemigrations --check --dry-run` → `No changes detected`; `check` → 0 issues; `AIRun.output` cifrado no Postgres e descriptografado em `dict`; TOTP, rate limit (429), MTC, pré-anamnese anônima, PDF, BI, webhook (403 sem token), static local e simulação DPS todos validados. **Nada enviado ao GitHub.** | `[x]` Concluído |
| 2026-12-22 21:05 | Auditoria final & v1.31.0 | Corrigidos 3 links de **logout** (Django 5 exige `POST` + CSRF em `base.html` desktop/mobile e `2fa_verify.html` — `GET` retornava `405`), chave `NOME_CONSULTORIO` em `orientacoes_pdf.py`, botões de paginação e `DPS` em `fiscal/list.html`, campos de segredo de webhook em `Ajustes → Pagamentos`; atualizados `README.md`, `docs/ARQUITETURA.md`, `docs/LGPD.md` (v1.2), `CHANGELOG.md`, `ajuda.html` e rodapé `v1.31.0`. | `[x]` Validado |
| 2026-12-22 21:03 | Screenshots & Galeria | Recapturadas todas as **27 telas** do sistema (`docs/img/*.png`, `1440×900`, zero erros JS/HTTP); corrigida quebra de linha `"Dom"` em `templates/financeiro/bi.html`; `README.md` atualizado com seção detalhada página a página e todas as 27 imagens. | `[x]` Concluído |
| 2026-12-22 21:04 | Limpeza de menu | Removido link **Admin Django** do menu lateral (`templates/base.html`); rota `/admin/` mantida sem link no menu apenas para manutenção técnica (`docs/LGPD.md` atualizado). | `[x]` Validado |
| 2026-12-22 21:08 | Redesign Planos, Custos Fixos & Pagamentos | Corrigida tag quebrada `{% extends "base.html"}` (sem `%`) em `planos.html` e `custos_fixos.html`; corrigido `PlanoForm.clean_valor()` (`Decimal.strip()` → `CharField`); adicionados KPIs, coluna **Valor/sessão**, chips clicáveis de sugestão em custos fixos e redesign de **Ajustes → Pagamentos** em 3 cards (grade de taxas, API de cobrança, webhooks). Screenshots `financeiro_planos.png`, `financeiro_custos_fixos.png` e `ajustes_pagamentos.png` recapturadas e revisadas. | `[x]` Validado |
| 2026-12-22 21:30 | v1.32.0 (Blocos 1–3) | Corrigidos bugs reais (`messages` shadow em `/comunicacao/`, `EncryptedCharField` `TextInput`, `datetime-local` em `AppointmentForm`, `clean_telefone`, filtros do extrato, dropdown Fiscal, casas decimais, `disabled` em inputs ocultos do modal cobrança e hardening `PRE_ANAMNESE_ATIVA=0`); criados `static/acuos.css` + Dark Mode, `static/manifest.json` (PWA), Top App Bar mobile, `Ctrl+K`, Dashboard operacional, agenda mobile/bloqueios/cliques na grade/rota domicílio, gravador de áudio 3 opções (gravação direta/upload/texto), timer de agulhas, chips MTC, biblioteca de protocolos, Declaração & Prontuário PDF, lançamento mensal de fixos, break-even/meta BI, validade de pacotes, pacote contador ZIP e aba `Ajustes → Sistema`. | `[x]` Validado |
| 2026-12-22 21:35 | Verificação v1.32.0 | `MALFORMED TAGS: []`; migrations `agenda.0005` e `prontuario.0009` aplicadas; `makemigrations --check` → `No changes detected`; `check` → 0 issues; 24/24 rotas GET HTTP 200; Playwright Desktop (`1440×900` + Dark Mode) e Mobile (`390×844`) → `ERRORS: []`; visual revisado (ajustado card lateral de `fiscal/list.html`). **Achado extra pela nova aba Sistema:** 12 falhas pré-existentes no worker `django-q2` (`encerrar_inativos`, `purgar_audios_antigos` e `backup_agendado` recebendo argumento posicional inesperado). | `[x]` Concluído |
| 2026-12-22 21:53 | Release v1.32.0 (GitHub) | Blindadas tasks `django-q2` (`*args, **kwargs` em `encerrar_inativos`, `purgar_audios_antigos` e `backup_agendado`; `DoesNotExist` em `gerar_ajuste_pos_sessao`), reconstruídos `web`/`worker`, limpas 12 falhas históricas, recapturadas 31 screenshots `v1.32.0` em `docs/img/` (incluindo `dashboard_dark.png`, `mobile_dashboard.png`, `protocolos.png`, `ajustes_sistema.png`), atualizado `README.md`/`CHANGELOG.md` e publicado em `origin main`. | `[x]` Concluído |
| 2026-12-22 22:08 | v1.32.1 — NPM HTTPS & áudio desktop | Removido container temporário `:8443`/CA local; Django endurecido p/ **Nginx Proxy Manager** (HTTPS Force SSL + Access List + Login + 2FA, `HTTPS_ONLY`, `/robots.txt`, `noindex`, manifest `use-credentials`, guia NPM em `Ajustes → Sistema`); corrigida classe `grav-status` em `static/acuos_audio.js` + `requestData()`, auto-fallback WAV 16 kHz e `devicechange`; `ia/audio_utils.py` + 25 MB + AJAX anamnese. Validado E2E (`TEST_A`/`TEST_B`/`TEST_C`, `NPM HTTPS CSRF + WAV UPLOAD` + `Whisper local`). Screenshots `login.png`, `ajustes_sistema.png` e `atendimento.png` atualizadas e publicada em `origin main`. | `[x]` Concluído |
| 2026-12-23 | v1.33.0 — Rebrand AcuOS + novo logo, Mapa SVG sincronizado, Insumos compactos, Base MTC, 44 Protocolos & Docs | Rebrand completo para **AcuOS** (`templates/`, `static/manifest.json`, `core/`, `financeiro/`, `fiscal/`, `docs/`, `README.md`, `ajuda.html`) + novo logo vetorial Wu Xing + agulha + ponto Qi (`static/logo.svg`, `static/favicon.svg`, `docs/img/logo.png` 512px); **Mapa Anatômico SVG grande sincronizado com Plano IA** (`prontuario/pontos_mtc.py`, `static/acuos_mapa_pontos.js`, `/atender/pontos/`); **tabela compacta de Insumos + Salvar tudo sem encerrar** (`AtendimentoAberto.rascunho`, `/atender/rascunho/`); **Base de Conhecimento MTC em 5 abas** (`/prontuario/base-mtc/`, `base_mtc_data.py`, `acuos_base_mtc.js`); **Biblioteca de Protocolos em 2 partes** (customizados + 44 clássicos MTC em `protocolos_mtc.py`); manual `ajuda.html` atualizado com Dark Mode; todas as **34 capturas** + `logo.png` recapturadas. | `[x]` Concluído |
| 2026-12-23 | v1.4.0 — 66 Protocolos MTC separados + Base MTC enriquecida | Separados **56 protocolos sistêmicos (9 categorias, filtros Só Agulhas 32 / Com Moxa 19 / Só Moxabustão 2 / Com Ventosa 8)** de **10 protocolos exclusivos de Auriculoterapia** + aba **Meus Protocolos** (`protocolos_mtc.py`, `protocolos.html`, `atendimento.html`); +12 pontos auriculares em `pontos_mtc.py` (159 total); cautela gestacional auricular; **Base MTC** com 127/132 fichas completas, deep-links, expansão inline, Relógio 24h ao vivo, Mu/Shu/Yuan, 10 Combinações Clássicas e busca auricular (8 prot. rápidos); Ajuda, `README.md`, docs e capturas atualizados para `v1.4.0`. | `[x]` Concluído |
