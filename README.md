# AcupunctureOS — Sistema de Gestão para Consultório de Acupuntura

Sistema web interno para o acupunturista gerenciar **pacientes, agenda, anamnese, evolução clínica e planos de tratamento com apoio de IA**.

**Escopo atual:** uso exclusivo do profissional. Não há site público, portal do paciente nem integração com WhatsApp — a comunicação com pacientes é manual/externa ao sistema.

## Principais funcionalidades

- **Agenda visual** (estilo Google Calendar) com visões dia/semana/mês, expediente configurável e formulário com resumo do paciente
- **Pacientes** com ID único (`PAC-0001`), busca ao vivo sem acentos, pacotes de sessões com baixa automática e situação de pagamento
- **Anamnese** com roteiro guiado passo a passo + transcrição de áudio por IA (Whisper)
- **Notas rápidas** com autosave a cada 15s durante a consulta
- **Atendimento** com sugestão de plano da IA e decisão do profissional (seguir/desviar com justificativa obrigatória)
- **Planos de tratamento** versionados com assinatura humana e ajuste automático pós-sessão
- **Financeiro** completo: entradas/saídas, taxas, impostos provisionados, dashboard mensal e baixa de sessões
- **Fiscal**: recibo em PDF automático a partir de pagamentos (ou avulso), NFS-e com dados prontos p/ Emissor Nacional (gov.br/nfse), registro de nº/chave oficial, cancelamento guiado em 2 etapas, envio por e-mail

### E-mail (SMTP local)

O servidor roda **Postfix** como servidor SMTP local: os containers enviam para `172.18.0.1:25` (gateway Docker) e o Postfix entrega diretamente aos destinatários — sem depender de serviço externo. Configurado por padrão; para usar um relay externo (Gmail, SES etc.), preencha `EMAIL_HOST`/`EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD` em **Fiscal → Configuração → SMTP**.

> **Entregabilidade**: o IP do VPS não tem registro SPF nem domínio próprio, e o PTR é o padrão do provedor (`ns552120.ip-142-44-139.net`). E-mails podem cair em spam. Para melhorar: registrar um domínio, configurar SPF/DKIM e PTR no painel do provedor — ou usar um relay transacional (SES, Resend, Gmail SMTP).
- **IA multi-provider** (Claude, Groq, OpenRouter, OpenAI, Ollama) com seleção de modelo, teste e logs de consumo
- **LGPD**: consentimento do paciente, dados sensíveis pseudonimizados antes da IA, auditoria de cada chamada

## Capturas de tela

| Dashboard | Agenda (semana) |
|---|---|
| ![Dashboard](docs/img/dashboard.png) | ![Agenda](docs/img/agenda.png) |

| Pacientes | Financeiro |
|---|---|
| ![Pacientes](docs/img/pacientes.png) | ![Financeiro](docs/img/financeiro.png) |

| Ficha do paciente | Agenda (mês) | Ajustes |
|---|---|---|
| ![Paciente](docs/img/paciente.png) | ![Agenda mês](docs/img/agenda_mes.png) | ![Ajustes](docs/img/ajustes.png) |

---

## 1. Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python + Django 5.x |
| Banco | PostgreSQL 16 |
| Fila/tarefas | django-q2 (`qcluster`) |
| Frontend | Templates Django + HTMX/Bootstrap |
| IA | Providers intercambiáveis: **Claude, Groq, OpenRouter, OpenAI e Ollama (local)** — seleção, listagem de modelos e teste pela tela de Ajustes; **Groq Whisper** para transcrição de áudio |
| Deploy | Docker Compose (3 containers) |
| Acesso | WireGuard VPN (porta 8000 só na VPN) |

## 2. Arquitetura

```
WireGuard VPN
     │
     ▼
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│  web        │─────▶│  db          │      │  worker     │
│  gunicorn   │      │  postgres16  │      │  qcluster   │
│  :8000      │      │              │      │  (jobs IA)  │
└─────────────┘      └──────────────┘      └──────┬──────┘
                                                  │
                          APIs externas ◀─────────┤
                          (Anthropic, Groq)       │
```

- **web** — aplicação Django servida por gunicorn na porta 8000.
- **worker** — `python manage.py qcluster`; executa tasks assíncronas de IA (transcrição, estruturação, plano).
- **db** — PostgreSQL 16 Alpine, tuning leve para VPS pequena (`shared_buffers=256MB`).

Volumes Docker: `pgdata` (banco), `media` (áudios/anexos).

## 3. Módulos

| App | Conteúdo |
|---|---|
| `core` | Dashboard, `Setting` (chaves de API/config), tela de **Ajustes** em abas (Provedor de IA / Transcrição / WhatsApp / Preferências / Consumo e logs), widgets da barra lateral via `context_processors.sidebar_stats` |
| `pacientes` | `Patient` (cadastro completo + endereço + tags, ID legível `PAC-0001` via `codigo`, exibido em lista/ficha/selects) e `Consent` (LGPD). Listagem com **busca ao vivo (HTMX, debounce) ignorando acentos e pontuação**, filtros de pagamento (em dia / a receber / sem lançamentos) e pacote (ativo/esgotado/sem), ordenação (nome, cadastro, próxima consulta, nº de sessões, uso de pacote); colunas mostram sessões realizadas, progresso do pacote (ex.: 2/10 — faltam 8, com barra) e próxima consulta. Ficha do paciente com barra de botões WhatsApp e resumo financeiro |
| `agenda` | `Appointment` (status, origem, local) e `SessionPackage` (pacotes de sessões). Agenda visual estilo Google Calendar em `/agenda/` com visões **Dia / Semana / Mês** (mês mostra todos os dias da grade, "+N mais" em dias cheios, fins de semana sombreados), navegação ‹ › + Hoje, blocos proporcionais à duração real coloridos por status e "+ Agendar" que já abre o form no dia/semana visível. **Configurações da agenda** em Ajustes → Preferências: `AGENDA_HORA_INI`/`AGENDA_HORA_FIM` (janela do grid, padrão 7h–22h — corta horários fora do expediente) e `AGENDA_MOSTRAR_FDS` (0 = semana só Seg–Sex). Form de agendamento em 2 colunas com cards numerados, badge de duração calculada, resumo lateral do paciente ao vivo (pacote, pagamento, próxima consulta via `GET /agenda/api/paciente/<id>/resumo/`) e pré-seleção por `?patient=`/`?data=` |
| `prontuario` | `Anamnesis` (inicial/retorno + roteiro guiado), `SessionNote` (com decisão sobre o plano), `TreatmentPlan`, `AIRun` — fluxo de **assinatura humana** |
| `comunicacao` | `Message` — fila de mensagens com geração de link `wa.me` (uso manual) e templates editáveis (`comunicacao/msgs.py`) |
| `financeiro` | `Transaction` (entradas/saídas com taxas e impostos), dashboard e extrato |
| `fiscal` | `DocumentoFiscal` (recibo/NFS-e) — recibo PDF automático com dados do paciente, numeração sequencial, ISS calculado, envio por e-mail via SMTP configurável, preparação de dados para NFS-e (portal/webservice) |
| `ia` | Providers LLM (`claude/groq/openrouter/openai/ollama`), providers de transcrição (`groq-whisper`/`local faster-whisper`), prompts, serviços de IA, expurgo de áudios |

### Dashboard (`/`)

- Cards de totais: consultas na semana, hoje, pacientes, mensagens pendentes.
- **Hoje** e **Resto da semana** em formato de tabela (hora, paciente com badge de pacote, local, status colorido, pagamento, ações — botão Atender).
- **Barra lateral** com widgets sempre visíveis: consultas de hoje, total a receber, pacotes acabando (≤2 sessões) e resumo (pacientes/msgs pendentes) — via `core/context_processors.py`.

### Fluxo de IA (`ia/services.py`)

1. **Anamnese por áudio** — o profissional grava/digita; `transcrever_e_estruturar_anamnese` transcreve via Whisper (Groq) e estrutura as respostas em JSON via LLM, **mesclando** com o que já foi preenchido no roteiro (a IA não apaga respostas manuais).
2. **Plano de tratamento** — `gerar_plano_tratamento` envia anamnese pseudonimizada + histórico recente ao LLM e cria `TreatmentPlan` com status `proposto`.
3. **Ajuste pós-sessão** — `gerar_ajuste_pos_sessao` roda automaticamente após cada atendimento registrado e propõe uma nova versão do plano considerando a evolução.
4. **Auditoria** — toda chamada gera `AIRun` (finalidade, modelo, status, tokens/decisão). Sugestões **nunca entram no prontuário sem aprovação** do profissional.
5. **Privacidade** — `pseudonimizar_paciente` remove identificadores antes de enviar dados à API de IA.

### Roteiro guiado de anamnese (`prontuario/roteiro.py`)

- **Anamnese inicial** (`ROTEIRO_INICIAL`): 5 seções — queixa principal, história, saúde geral/segurança, sinais MTC, observação do profissional (língua/pulso).
- **Mini-anamnese de retorno** (`ROTEIRO_RETORNO`): 4 seções curtas — evolução desde a última sessão, rotina/sinais, mudanças de saúde, observação.
- O wizard salva campo a campo em `payload` JSON (mesmo schema da IA) e aceita áudio/transcrição em paralelo.

### Notas rápidas (fala do paciente)

Componente `templates/prontuario/_notas_rapidas.html` — box retrátil para digitar o que o paciente fala durante a consulta:

- **Autosave a cada 15s** + ao fechar/minimizar a aba e antes de submits; indicador "salvo HH:MM:SS".
- **Modo `server`** (wizard de anamnese): grava direto em `Anamnesis.transcricao` via `POST /prontuario/anamnese/<id>/transcricao/` — é a mesma transcrição que a IA usa para estruturar.
- **Modo `local`** (atendimento): salva em `localStorage` e pode anexar o texto ao campo Subjetivo; o formulário inteiro do atendimento também tem rascunho automático em `localStorage` com aviso de restauração e botão descartar.
- Estado de aberto/fechado persiste por `localStorage` — o profissional escolhe quando usar.

### Tela de atendimento (`/prontuario/paciente/<id>/atender/`)

Fluxo da sessão presencial:

1. Profissional abre a ficha → clica **Atender** (ou Dashboard → Atender).
2. Vê a sugestão do plano vigente (hipóteses MTC, princípio, pontos com justificativa, alertas de segurança).
3. Decide: **seguiu o plano**, **seguiu com ajustes** ou **improvisou** — nos dois últimos casos a **justificativa é obrigatória**.
4. Registra a evolução SOAP + pontos/técnicas realmente aplicados → `SessionNote` vinculado ao agendamento e ao plano de referência.
5. Agendamento é baixado como `concluido` e sessão do pacote é consumida automaticamente.
6. A IA é enfileirada para propor o ajuste do plano.

### Financeiro (`/financeiro/`)

- `Transaction`: entradas/saídas com categoria, método, status (previsto/efetivado/cancelado), taxa do meio de pagamento e **imposto provisionado** (percentual configurável em `FINANCEIRO_IMPOSTO_PCT`, auto-calculado sobre entradas efetivadas).
- Dashboard mensal: entradas recebidas, a receber, saídas, saldo, taxas, impostos, entradas por categoria, **sessões concluídas sem baixa** (com botão de baixa em 1 clique) e últimas transações.
- Extrato com filtros por tipo/status/mês; ficha do paciente mostra recebido/a receber.

### Gestão de provedores de IA (Ajustes → Provedor de IA)

- **Seleção do provedor** via `LLM_PROVIDER` (`claude`, `groq`, `openrouter`, `openai`, `ollama`).
- **Listar modelos** — botão consulta `/models` do provedor e permite clicar em "Usar este" para definir o modelo ativo.
- **Testar** — chamada mínima de validação de credencial/modelo.
- **Tabela de status** mostra provedor ativo, modelo configurado e se a credencial existe.
- Novos provedores OpenAI-compatíveis = 1 subclasse de `OpenAICompatProvider` em `ia/providers.py` + entrada em `PROVIDERS` e `KNOWN_SETTINGS`.
- **Transcrição** independente do LLM: `TRANSCRICAO_PROVIDER` = `groq` (API Whisper) ou `local` (**faster-whisper rodando no worker, sem API** — modelo `WHISPER_LOCAL_MODEL` tiny/base/small, baixado 1x para `media/whisper_models`). O LLM então estrutura e corrige erros de transcrição no JSON da anamnese.
- **Ciclo de vida do áudio bruto**: `AUDIO_APAGAR_APOS_PROCESSAR=1` (padrão) apaga o arquivo logo após transcrever; `AUDIO_RETENCAO_DIAS` (padrão 7) faz expurgo diário via django-q2 (`purgar_audios`, 3h) de áudios processados antigos. Aba Transcrição mostra status do serviço + uso de disco (mídia total, áudios brutos).
- **Logs** (aba Consumo e logs): filtro por status/finalidade, provider, modelo, tokens e custo estimado por execução.

Providers configuráveis via `Setting` (tela de Ajustes) ou variáveis de ambiente — sem deploy para trocar de modelo/chave.

### WhatsApp do escritório (Ajustes → WhatsApp)

- Configura número, nome de exibição, assinatura e **modelos de mensagem** (`MSG_CONFIRMACAO`, `MSG_LEMBRETE`, `MSG_RETORNO`, `MSG_PAGAMENTO`) com placeholders `{nome} {data} {hora} {clinica} {assinatura} {link}` e preview renderizado.
- `comunicacao/msgs.py` renderiza os templates; a tela de nova mensagem aceita `?tipo=X&patient=Y&appointment=Z` para pré-preencher.
- Ficha do paciente tem botões de atalho para cada modelo.

## 4. Acesso e autenticação

- **URL:** `http://<ip-wireguard>:8000` — acesso somente pela VPN WireGuard; sem porta pública.
- **Login:** `/accounts/login/` — usuário/senha Django obrigatório em todas as views (`@login_required` em 100% das rotas).
- **Conta do proprietário:** usuário `admin` (superuser). Trocar senha em `/admin/` ou via SSH:
  `cd /opt/acuos && docker compose exec web python manage.py changepassword admin`
- **Política de senha:** mín. 10 caracteres, sem senhas comuns (validadores ativos).
- **Sessão:** expira em 10h, renovada a cada request.
- Tela de login exibe instruções de recuperação de senha em fonte pequena e rodapé "AcupunctureOS v1.01 — Todos os direitos reservados".

## 5. Ambiente do servidor

| Recurso | Valor |
|---|---|
| VPS | 5 vCPU / **3.4 GB RAM** / **20 GB disco** (19% usado) |
| SO | Ubuntu 24.04 LTS |
| Consumo atual dos containers | ~250 MB RAM total |

**Capacidade:** suficiente para uso solo (~60–160 sessões/mês). O gargalo é o **disco de 20 GB** — imagens Docker ocupam ~2 GB e mídia/backup crescem. Se migrar para produção, preferir VPS de 8 GB / 80–100 GB.

## 6. Custos mensais estimados

| Item | Custo |
|---|---|
| VPS | o que já é pago (único custo fixo relevante) |
| Domínio / site público | R$ 0 (fora de escopo) |
| WhatsApp | R$ 0 (fora de escopo) |
| Gateway de pagamento | R$ 0 (registro manual) |
| VPN | R$ 0 (WireGuard) |
| Backup offsite (B2/R2) | < R$ 1–5 |
| **IA (Claude/Groq)** | **R$ 15–75/mês** conforme volume |
| **Total** | **~R$ 20–100/mês** |

### Otimização de custo de IA

- Usar **Haiku/Groq llama-3.3-70b** para estruturação; modelo forte só para plano.
- Contexto já é enviado de forma enxuta (só anamnese + últimas 3 versões).
- Configurar teto de gasto na conta do provedor de IA.

## 7. Operação

### Subir / atualizar

```bash
cd /opt/acuos
docker compose up -d --build
```

### Comandos úteis

```bash
docker compose logs -f web          # logs da aplicação
docker compose exec web python manage.py shell
docker compose exec web python manage.py seed_demo   # dados de demonstração
docker stats                        # consumo de recursos
```

### Backup (a implementar — prioritário)

```bash
# Exemplo: dump diário criptografado → Backblaze B2
docker compose exec db pg_dump -U acuos acuos | gzip | age -r <chave> > backup-$(date +%F).sql.gz.age
# + enviar ao B2 e testar restore periodicamente
```

**RPO alvo:** diário; **RTO alvo:** < 1h.** Testar restore antes de confiar.

## 8. Variáveis de ambiente (`.env`)

| Variável | Uso |
|---|---|
| `POSTGRES_DB/USER/PASSWORD` | Banco de dados |
| `DATABASE_URL` | Montada automaticamente no compose |
| `ANTHROPIC_API_KEY`, `CLAUDE_MODEL` | Provider Claude (via `Setting` ou env) |
| `GROQ_API_KEY`, `GROQ_WHISPER_MODEL`, `GROQ_LLM_MODEL` | Provider Groq (LLM + transcrição) |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | Provider OpenRouter |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Provider OpenAI |
| `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | Provider Ollama local (sem chave) |
| `SITE_WHATSAPP_NUMBER` | Número exibido em links wa.me (legado; preferir `WHATSAPP_NUMERO`) |
| `ALLOWED_HOSTS` | Hosts permitidos (restringir quando possível) |
| `DEBUG` | `0` em produção |

Chaves de API também podem ser gerenciadas pela tela de **Ajustes** (`core.Setting`) sem alterar `.env`.

## 9. Roadmap / pendências

| Prioridade | Item | Status |
|---|---|---|
| 🔴 Alta | Backup automático criptografado + teste de restore | Pendente |
| 🔴 Alta | 2FA/autenticação forte no login | Pendente |
| 🟡 Média | Chave de API de IA configurada (Ajustes) — sem ela os recursos de IA falham | Pendente |
| 🟡 Média | Escalas de desfecho (EVA etc.) + gráficos de evolução | Pendente |
| 🟡 Média | Regras determinísticas de contraindicação (gestação, marcapasso, anticoagulantes) em código | Pendente |
| 🟡 Média | Gateway de pagamento (Asaas/Mercado Pago) p/ baixa automática | Pendente |
| 🟢 Baixa | Relatórios anuais / exportação contábil | Pendente |
| ⚪ Futuro | Site público / WhatsApp Cloud API — **fora de escopo atual** | Não planejado |

## 10. Segurança e LGPD

Documentação completa em **[docs/LGPD.md](docs/LGPD.md)** — inventário de dados,
bases legais, direitos do titular, retenção, pseudonimização para IA e resposta
a incidentes.

### Acesso (single-tenant)

- Painel acessível **somente via WireGuard VPN** (sem porta pública).
- Login Django obrigatório em todas as views; usuário único do proprietário.
- Senha com validadores fortes (mín. 10 chars, sem senhas comuns).
- Sessão expira após 10h; `SESSION_SAVE_EVERY_REQUEST` renova o cookie.
- `.env` e `media/` fora do git (ver `.gitignore`).

### Notas LGPD

- Dados de saúde = dados sensíveis (art. 11 LGPD).
- `Consent` registra tipo, versão do texto, timestamp e IP.
- IA recebe dados **pseudonimizados**; `AIRun` audita cada chamada.
- Todo plano/sugestão exige aprovação humana (`status: proposto → aprovado`).
- Retenção de prontuário: mínimo 20 anos (ver docs/LGPD.md §6).

## 11. Decisões registradas

- **Sem site público e sem WhatsApp** — escopo confirmado: ferramenta interna do profissional.
- **IA como copiloto, não decisor** — diagnóstico/conduta sempre revisados e assinados pelo profissional.
- **Providers intercambiáveis** — Claude e Groq prontos; adicionar novos = 1 classe em `ia/providers.py`.
- **Monolito Django** — simples de manter, sem microsserviços.
