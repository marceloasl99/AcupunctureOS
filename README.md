# AcupunctureOS

**Sistema de gestão completo para consultório de acupuntura** — agenda, pacientes, prontuário, anamnese com IA, planos de tratamento, financeiro, fiscal e comunicação, tudo em um só lugar.

> Versão atual: **v1.01** — uso exclusivo do profissional, hospedado em VPS própria com acesso restrito por VPN WireGuard. Não é um SaaS: os dados ficam no seu servidor.

---

## Sumário

1. [O que o sistema faz](#1-o-que-o-sistema-faz)
2. [Stack e arquitetura](#2-stack-e-arquitetura)
3. [Como acessar](#3-como-acessar)
4. [Tour pelas telas](#4-tour-pelas-telas)
5. [Como a IA trabalha](#5-como-a-ia-trabalha)
6. [Fiscal: recibos e NFS-e](#6-fiscal-recibos-e-nfse)
7. [E-mail (SMTP local)](#7-e-mail-smtp-local)
8. [Segurança e LGPD](#8-segurança-e-lgpd)
9. [Operação do servidor](#9-operação-do-servidor)
10. [Variáveis de ambiente](#10-variáveis-de-ambiente)
11. [Custos](#11-custos)
12. [Roadmap](#12-roadmap)
13. [Decisões de projeto](#13-decisões-de-projeto)

---

## 1. O que o sistema faz

| Área | O que resolve |
|---|---|
| **Agenda** | Calendário visual (dia/semana/mês) com expediente configurável, duração real dos atendimentos e formulário que já mostra o resumo do paciente |
| **Pacientes** | Cadastro completo com ID único (`PAC-0001`), busca ao vivo sem se preocupar com acentos, pacotes de sessões com baixa automática (ex.: `2/10 — faltam 8`) e situação de pagamento |
| **Prontuário** | Anamnese inicial e de retorno com roteiro guiado passo a passo, notas rápidas com autosave durante a consulta, sessões de atendimento com horário de início/fim automático |
| **IA copiloto** | Transcreve áudio da consulta (Whisper), estrutura a anamnese, sugere plano de tratamento e propõe ajustes após cada sessão — **sempre com aprovação humana** |
| **Financeiro** | Entradas/saídas com taxas e impostos provisionados, dashboard mensal, extrato e vínculo com pacientes/pacotes |
| **Fiscal** | Recibo em PDF automático com dados do paciente, NFS-e com dados prontos para o Emissor Nacional, registro de número/chave oficial, cancelamento guiado e envio por e-mail |
| **Comunicação** | Templates de mensagem (confirmação, lembrete, retorno, pagamento) com geração de link `wa.me` para envio manual pelo WhatsApp |

**Princípio central:** a IA é copiloto, não decisora. Nenhuma sugestão entra no prontuário sem aprovação e assinatura do profissional.

---

## 2. Stack e arquitetura

| Camada | Tecnologia |
|---|---|
| Backend | Python + Django 5.x |
| Banco de dados | PostgreSQL 16 |
| Fila de tarefas | django-q2 (`qcluster`) — jobs de IA e expurgo de áudio |
| Frontend | Templates Django + HTMX + Bootstrap |
| IA — LLM | Providers intercambiáveis: **Claude, Groq, OpenRouter, OpenAI e Ollama (local)** |
| IA — Transcrição | **Groq Whisper** (API) ou **faster-whisper local** (sem API externa) |
| E-mail | **Postfix** local no servidor (SMTP próprio) |
| Deploy | Docker Compose — 3 containers |
| Acesso | WireGuard VPN — porta 8000 só existe dentro da VPN |

```
WireGuard VPN
     │
     ▼
┌─────────────┐      ┌──────────────┐      ┌──────────────┐      ┌─────────┐
│  web        │─────▶│  db          │      │  worker      │      │ Postfix │
│  gunicorn   │      │  postgres16  │      │  qcluster    │      │  :25    │
│  :8000      │      │              │      │  (jobs IA)   │      │ (host)  │
└─────────────┘      └──────────────┘      └──────┬───────┘      └─────────┘
                                                  │
                          APIs externas ◀─────────┤
                          (Anthropic, Groq,       │
                           OpenRouter, OpenAI,    │
                           Ollama)                │
```

- **web** — aplicação Django servida por gunicorn.
- **worker** — `qcluster`; executa transcrição, estruturação de anamnese, geração de planos e tarefas agendadas (expurgo de áudio, encerramento de atendimentos inativos).
- **db** — PostgreSQL 16 com tuning leve para VPS pequena.
- **Postfix** — roda no host (fora do Docker), recebe conexões do gateway Docker `172.18.0.1:25` e entrega e-mails direto, sem serviço externo.

Volumes Docker: `pgdata` (banco), `media` (áudios/anexos/PDFs/modelos Whisper).

---

## 3. Como acessar

- **URL:** `http://<ip-da-sua-wireguard>:8000` — conecte na VPN WireGuard antes.
- **Login:** `/accounts/login/` — usuário e senha obrigatórios em **todas** as telas.
- **Conta do proprietário:** usuário `admin`. Para trocar a senha:

  ```bash
  cd /opt/acuos
  docker compose exec web python manage.py changepassword admin
  ```

- **Sessão:** expira após 10 horas de uso.
- A tela de login mostra, em fonte pequena, o comando de recuperação de senha via SSH e o rodapé "AcupunctureOS v1.01 — Todos os direitos reservados".

---

## 4. Tour pelas telas

### 4.1 Dashboard (`/`)

A tela inicial responde "o que preciso fazer agora?":

- **Cards de totais** — consultas na semana, consultas hoje, total de pacientes, mensagens pendentes.
- **Hoje** — tabela com hora, paciente (com badge de pacote `usadas/total`), local, status colorido, situação de pagamento e botão **Atender**.
- **Resto da semana** — tabela agrupada por dia (um rótulo por dia abrindo todas as consultas), com os mesmos dados.
- **Iniciar atendimento** — botão que abre o seletor de paciente (próximos da agenda, qualquer paciente ou cadastrar novo) e já abre a sessão de atendimento.
- **Banner de atendimento aberto** — se houver sessão em aberto, aparece um aviso no topo com opção de encerrar.
- **Barra lateral** (sempre visível em todas as telas) — widgets com consultas de hoje, total a receber, **pacientes para reativar** (sem sessão há `RETORNO_DIAS`, padrão 30 — com link wa.me do modelo MSG_RETORNO), pacotes acabando (≤2 sessões), **estoque para repor** e resumo geral.
- **Lembretes para amanhã** — tabela com as consultas do dia seguinte e botão que abre o WhatsApp com a mensagem de lembrete já preenchida.

### 4.2 Agenda (`/agenda/`)

Calendário visual no estilo Google Calendar, com três visões:

| Visão | O que mostra |
|---|---|
| **Semana** (padrão) | Grade de dias × horário; cada bloco tem altura proporcional à duração real do agendamento |
| **Dia** | Mesma grade em coluna única, mais espaço por bloco |
| **Mês** | Calendário mensal completo (todos os dias da grade, inclusive vazios), com até 3 chips por dia + "+N mais" |

**Navegação:** `‹ Anterior` / `Próximo ›` anda conforme a visão ativa; botão **Hoje** volta para a data atual; as abas preservam a data ao trocar de visão.

**Blocos de agendamento** são coloridos por status:

| Cor | Status |
|---|---|
| Azul | Agendado |
| Verde | Confirmado |
| Âmbar | Em atendimento |
| Cinza | Concluído |
| Vermelho | Faltou |
| Cinza riscado | Cancelado |
| Roxo | Remarcado |

**Configurações da agenda** (Ajustes → Preferências):

- `AGENDA_HORA_INI` / `AGENDA_HORA_FIM` — janela de horas do grid (padrão 7h–22h). Atendimentos fora do expediente ficam cortados nas bordas.
- `AGENDA_MOSTRAR_FDS` — `0` mostra só dias úteis na visão semana; `1` inclui sábado e domingo.

**Formulário de agendamento** (`+ Agendar`) — layout em 2 colunas:

- **Esquerda:** paciente (select com `PAC-XXXX — Nome` ou nome livre), data/hora início e fim com badge de duração calculada automaticamente, local, status, valor, vínculo a pacote de sessões e observações.
- **Direita:** cartão do paciente que atualiza ao vivo — nome, ID, idade, telefone, nº de sessões, pacote com progresso, situação de pagamento e próxima consulta.
- Atalhos: `?data=AAAA-MM-DD` pré-preenche a data; `?patient=<id>` pré-seleciona o paciente.

### 4.3 Pacientes (`/pacientes/`)

- **Busca ao vivo** — digite e a tabela filtra na hora (HTMX, sem recarregar), ignorando acentos e pontuação: "andre" encontra "André". Telefone compara só pelos dígitos.
- **Filtros combináveis:** pagamento (em dia / a receber / sem lançamentos), pacote (ativo / esgotado / sem) e ordenação (nome, mais recentes, próxima consulta, mais sessões, uso de pacote).
- **ID único:** cada paciente tem `PAC-0001`, `PAC-0002`… exibido na lista, na ficha e em todos os selects.
- **Tabela enriquecida:** sessões realizadas, pacote com progresso (`2/10 · faltam 8` + barra), próxima consulta agendada, situação de pagamento ("a receber R$ X" / "em dia" / "sem lançamentos") e data de cadastro.
- **Ficha do paciente** (`/pacientes/<id>/`) — dados cadastrais completos (endereço fiscal incluído), consentimento LGPD, histórico de sessões, planos, transações e documentos fiscais; botões de atalho para templates de WhatsApp.

### 4.4 Prontuário e atendimento

#### Anamnese

Dois roteiros guiados passo a passo (`prontuario/roteiro.py`):

- **Anamnese inicial** — 5 seções: queixa principal, história, saúde geral/segurança, sinais MTC, observação do profissional (língua/pulso).
- **Mini-anamnese de retorno** — 4 seções curtas: evolução desde a última sessão, rotina/sinais, mudanças de saúde, observação.

O wizard salva campo a campo (nada se perde) e aceita **áudio ou texto digitado em paralelo** — a transcrição é a mesma que a IA usa para estruturar.

#### Notas rápidas

Caixa retrátil disponível na anamnese e no atendimento para anotar o que o paciente fala durante a consulta:

- **Autosave a cada 15 segundos** + ao fechar a aba e antes de enviar formulários.
- Na anamnese, grava direto na transcrição; no atendimento, fica em rascunho local e pode ser anexada ao campo subjetivo.
- O formulário do atendimento inteiro também tem rascunho automático com aviso de restauração.

#### Sessão de atendimento (`AtendimentoAberto`)

Fluxo pensado para o momento real da consulta:

1. **Dashboard → "▶ Iniciar atendimento"** (ou botão Atender na agenda/ficha) → escolhe o paciente: próximos da agenda, qualquer paciente ou cadastrar novo.
2. A sessão abre automaticamente com número da sessão (`Sessão nº X`), paciente e agendamento vinculado.
3. Se já houver **outro atendimento aberto**, o sistema avisa e oferece fechar o anterior ou manter ambos.
4. Durante a sessão: notas rápidas, áudio, plano vigente e decisão do profissional.
5. **Encerramento:**
   - **Salvar e encerrar** — registra a `SessionNote`, baixa o agendamento como concluído, consome sessão do pacote e enfileira o ajuste da IA.
   - **Encerrar sem salvar** — fecha a sessão sem registro.
   - **Automático** — 2 horas sem atividade → o worker fecha sozinho (`encerrado_como=auto`). Um ping a cada 60s mantém a sessão viva enquanto a aba está visível.

#### Planos de tratamento e IA

- O plano vigente mostra hipóteses MTC, princípio de tratamento, pontos com justificativa e alertas de segurança.
- O profissional decide: **seguiu o plano**, **seguiu com ajustes** ou **improvisou** — nos dois últimos a justificativa é obrigatória.
- Após cada sessão, a IA propõe automaticamente um ajuste do plano (nova versão), que só vale depois de aprovado.
- Todo plano passa por **assinatura humana** — nada entra no prontuário sem revisão.

### 4.5 Financeiro (`/financeiro/`)

- **Transações** de entrada e saída com categoria, método de pagamento, status (previsto / efetivado / cancelado), taxa do meio de pagamento e imposto provisionado (percentual configurável, calculado sobre entradas efetivadas).
- **Dashboard mensal:** entradas recebidas, a receber, saídas, saldo, taxas, impostos provisionados, sessões concluídas sem baixa (com botão de baixa em 1 clique) e últimas transações.
- **Extrato** com filtros por tipo, status e mês.
- Integração: atendimento concluído consome sessão de pacote; transações efetivadas aparecem como elegíveis para emissão de recibo/NFS-e.

### 4.6 Fiscal (`/fiscal/`)

Gestão de recibos e NFS-e — detalhes completos na [seção 6](#6-fiscal-recibos-e-nfse).

### 4.7 Comunicação (`/comunicacao/`)

- Fila de mensagens com geração de link `wa.me` — o envio é manual pelo WhatsApp do escritório.
- **Templates editáveis** em Ajustes → WhatsApp: confirmação, lembrete, retorno e pagamento, com placeholders (`{nome}`, `{data}`, `{hora}`, `{clinica}`, `{assinatura}`, `{link}`) e preview renderizado.
- A ficha do paciente tem botões de atalho para cada modelo.

### 4.8 Ajustes (`/core/ajustes/`)

Tela de configuração em abas:

| Aba | Conteúdo |
|---|---|
| **Provedor de IA** | Seleção de LLM (Claude/Groq/OpenRouter/OpenAI/Ollama), listagem de modelos do provedor, teste de credencial e tabela de status |
| **Transcrição** | Provider de áudio (Groq ou Whisper local), modelo, status do serviço e uso de disco de mídia |
| **WhatsApp** | Número, nome do escritório, assinatura e templates de mensagem com preview |
| **Preferências** | Nome do consultório, expediente da agenda, retenção de áudio, imposto provisionado |
| **Consumo e logs** | Histórico de chamadas de IA com filtro por status/finalidade, tokens e custo estimado |

Todas as configurações ficam no banco (`core.Setting`) — trocar modelo, chave de API ou preferência **não exige deploy**.

### 4.9 Estoque (`/estoque/`)

Controle de materiais de consumo do consultório (agulhas, moxa, álcool, papel para a maca, luvas, algodão, ventosas etc.):

- **Cadastro do material:** nome, unidade, estoque atual, consumo médio semanal, **uso por sessão**, estoque mínimo, fornecedor, prazo de entrega e custo unitário.
- **Categorias** com filtro rápido (agulhas, moxa, assepsia, proteção, acessórios, outros) e linhas compactas.
- **Previsão de reposição automática:** dias até o estoque zerar, data estimada de zeragem e **último dia para pedir** (zeragem − prazo de entrega do fornecedor).
- **Status por material:** `ok` / `atenção` / `comprar já` / `zerado` / `sem consumo`.
- **Custo por sessão:** cada material com "uso por sessão" + custo unitário gera um custo estimado; o rodapé da lista mostra o **custo total estimado por paciente** (ex.: ~R$13/sessão).
- **Movimentações:** entrada (compra), saída (uso) e ajuste de inventário — cada uma atualiza o saldo automaticamente.
- **Widget na barra lateral:** "Estoque p/ repor" aparece em todas as telas quando há material com atenção/comprar já/zerado.

#### Painel de custos (`/estoque/custos/`)

Visão única de todos os custos que compõem o preço de uma sessão:

- **Custos fixos mensais** (aluguel, luz, internet etc.) — rateados igualmente entre as sessões do mês. A média de sessões/mês é calculada automaticamente pelo histórico (últimos 90 dias) e pode ser fixada manualmente.
- **Custos por domicílio** (deslocamento/transporte) — somados ao custo apenas quando o atendimento é a domicílio.
- **Insumos** — detalhamento do custo de materiais por sessão.
- O imposto provisionado (configurado no Financeiro) é exibido como referência — incide sobre o valor cobrado, não sobre o custo.

#### Custo estimado na ficha do paciente

A ficha mostra o breakdown do custo por sessão: **insumos + rateio de fixos (+ deslocamento se domicílio)**, com o custo estimado do pacote restante quando há pacote ativo. Pacientes com custo variável podem ter um **valor manual** em "Ajustar" (campo *custo por sessão*) que substitui a estimativa automática.

---

## 5. Como a IA trabalha

### 5.1 Fluxo de transcrição e estruturação

1. O profissional grava ou digita o áudio da consulta.
2. **Whisper transcreve** — via API Groq ou faster-whisper local (CPU, sem enviar áudio para fora).
3. O **LLM estrutura** o texto em JSON (respostas da anamnese), **mesclando** com o que já foi preenchido manualmente — a IA nunca apaga respostas do profissional.
4. O prompt instrui o modelo a **corrigir erros de reconhecimento de fala** sem inventar dados.

### 5.2 Plano de tratamento

- `gerar_plano_tratamento` envia anamnese **pseudonimizada** (sem nome/contato) + histórico recente ao LLM.
- Cria `TreatmentPlan` com status `proposto` — visível para o profissional, mas só entra no prontuário após aprovação.

### 5.3 Ajuste pós-sessão

- `gerar_ajuste_pos_sessao` roda automaticamente após cada atendimento registrado.
- Propõe nova versão do plano considerando a evolução da sessão.

### 5.4 Auditoria e privacidade

- Toda chamada gera um registro `AIRun`: finalidade, provedor, modelo, tokens e decisão.
- `pseudonimizar_paciente` remove identificadores antes de qualquer envio à API de IA.
- Aba "Consumo e logs" permite revisar cada execução.

### 5.5 Whisper local vs. API

| | Whisper local (faster-whisper) | Groq Whisper (API) |
|---|---|---|
| Custo | R$ 0 | por minuto de áudio |
| Privacidade | áudio não sai do servidor | áudio vai para a Groq |
| Velocidade | mais lento (CPU) | rápido (GPU) |
| Modelo | tiny / **base** (padrão) / small | whisper-large-v3 |

O modelo local é baixado uma única vez para `media/whisper_models` (volume persistente). O `base` é o padrão recomendado para a VPS de 3.4 GB — `small` pode estourar a memória.

### 5.6 Gestão do áudio bruto

Para não encher o disco:

- `AUDIO_APAGAR_APOS_PROCESSAR=1` (padrão) — o arquivo de áudio é apagado logo após a transcrição; ficam só o texto e os dados estruturados.
- `AUDIO_RETENCAO_DIAS=7` (padrão) — task diária remove áudios processados antigos. Áudios **não processados são preservados** para nova tentativa.
- A aba Transcrição mostra status do serviço e uso de disco (mídia total, áudios brutos em MB).

---

## 6. Fiscal: recibos e NFS-e

### 6.1 Obrigações em São Paulo (resumo)

- **MEI:** NFS-e obrigatória **somente quando o cliente é CNPJ**, e deve ser emitida pelo **Emissor Nacional** (gov.br/nfse — portal web ou app). Para pessoa física, **recibo é suficiente**.
- **Autônomo/Simples:** NFS-e via Ambiente Nacional ou sistema municipal.
- Este sistema **não emite a NFS-e automaticamente** — prepara todos os dados e gerencia o ciclo; a emissão oficial acontece no portal gov.br/nfse.

### 6.2 O que o sistema faz

- **Recibo automático** — PDF com dados do consultório + dados fiscais do paciente (nome fiscal, CPF/CNPJ, endereço — já cadastrados na ficha), numeração sequencial (`REC-00001`…), ISS calculado pela alíquota configurável.
- **Emissão a partir de pagamento** — toda transação de entrada efetivada aparece como elegível; um clique gera o documento.
- **Emissão avulsa** — para valores sem transação vinculada.
- **Envio por e-mail** — PDF anexado via SMTP local (ver seção 7).
- **NFS-e** — gera rascunho com payload completo (prestador, tomador, código de serviço, valores, ISS) baixável em JSON para uso no Emissor Nacional.

### 6.3 Ciclo de vida do documento

```
Recibo:   rascunho → emitido → (cancelado)
NFS-e:    rascunho → emitido → cancelamento_solicitado → cancelado
```

- **"Emitida?"** — formulário para registrar número oficial, chave de acesso, código de verificação e data de emissão (dados que aparecem na nota do portal).
- **Cancelamento de NFS-e** — fluxo em 2 etapas: solicitar aqui → cancelar no Emissor Nacional → confirmar aqui. Recibos e rascunhos cancelam direto.
- **Botão "Portal"** — abre o Emissor Nacional para consulta/cancelamento.

### 6.4 Configuração (`/fiscal/config/`)

Dados do prestador (CNPJ/CPF, endereço, inscrição municipal), regime tributário, código de serviço (LC 116), alíquota de ISS, série RPS e SMTP para envio de e-mails.

> **Automação via API:** a API da NFS-e Nacional existe, mas exige **certificado digital e-CNPJ A1** + credenciamento no Painel do Contribuinte. Quando o certificado estiver disponível, a integração pode ser implementada.

---

## 7. E-mail (SMTP local)

O servidor roda **Postfix** como servidor SMTP próprio:

- Containers enviam para `172.18.0.1:25` (gateway Docker).
- Postfix entrega diretamente aos destinatários — sem Gmail, SendGrid ou custo extra.
- Restrito a redes locais — não é open relay.

**Configuração:** já ativa por padrão (`EMAIL_HOST=172.18.0.1`, `EMAIL_PORT=25`). Para usar relay externo (Gmail, Amazon SES, Resend), preencha `EMAIL_HOST`/`EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD` em **Fiscal → Configuração → SMTP**.

> **Entregabilidade:** o IP do VPS não tem SPF/DKIM nem domínio próprio, e o PTR é o padrão do provedor. E-mails podem cair em spam. Para melhorar: registrar um domínio, configurar SPF/DKIM e PTR no painel do provedor — ou usar um relay transacional.

---

## 8. Segurança e LGPD

Documentação completa em **[docs/LGPD.md](docs/LGPD.md)**.

### Acesso

- Painel acessível **somente via WireGuard VPN** — sem porta pública.
- Login Django obrigatório em 100% das views.
- Senha com validadores fortes (mín. 10 caracteres, sem senhas comuns).
- Sessão expira após 10h.
- `.env` e `media/` fora do git.

### Dados pessoais e sensíveis

- Dados de saúde = **dados sensíveis** (art. 11 LGPD).
- `Consent` registra tipo, versão do texto, timestamp e IP do paciente.
- IA recebe dados **pseudonimizados**; `AIRun` audita cada chamada.
- Todo plano/sugestão exige aprovação humana.
- Retenção de prontuário: mínimo **20 anos**.

---

## 9. Operação do servidor

### Subir / atualizar

```bash
cd /opt/acuos
docker compose up -d --build
```

### Comandos úteis

```bash
docker compose logs -f web              # logs da aplicação
docker compose exec web python manage.py shell
docker compose exec web python manage.py seed_demo   # dados de demonstração
docker compose exec web python manage.py changepassword admin
docker stats                            # consumo de recursos
```

### Backup

```bash
# Exemplo: dump diário criptografado → Backblaze B2
docker compose exec db pg_dump -U acuos acuos | gzip | age -r <chave> > backup-$(date +%F).sql.gz.age
# + enviar ao B2 e testar restore periodicamente
```

**RPO alvo:** diário · **RTO alvo:** < 1h · testar restore antes de confiar.

### Estrutura de pastas

```
/opt/acuos/
├── config/          # settings Django, urls
├── core/            # dashboard, settings, ajustes
├── pacientes/       # cadastro de pacientes + consentimento LGPD
├── agenda/          # agendamentos + pacotes de sessões
├── prontuario/      # anamnese, sessões, planos, IA
├── financeiro/      # transações, dashboard, extrato
├── fiscal/          # documentos fiscais (recibo/NFS-e)
├── comunicacao/     # mensagens + templates WhatsApp
├── ia/              # providers LLM, transcrição, prompts
├── templates/       # templates Django
├── docs/            # documentação (LGPD.md, img/)
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

---

## 10. Variáveis de ambiente (`.env`)

| Variável | Uso |
|---|---|
| `POSTGRES_DB/USER/PASSWORD` | Banco de dados |
| `DATABASE_URL` | Montada automaticamente no compose |
| `ANTHROPIC_API_KEY`, `CLAUDE_MODEL` | Provider Claude |
| `GROQ_API_KEY`, `GROQ_WHISPER_MODEL`, `GROQ_LLM_MODEL` | Provider Groq (LLM + transcrição) |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | Provider OpenRouter |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Provider OpenAI |
| `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | Provider Ollama local (sem chave) |
| `SITE_WHATSAPP_NUMBER` | Número em links wa.me (legado; preferir `WHATSAPP_NUMERO`) |
| `ALLOWED_HOSTS` | Hosts permitidos |
| `DEBUG` | `0` em produção |

Chaves de API e preferências também podem ser gerenciadas pela tela de **Ajustes** sem alterar `.env`.

---

## 11. Custos

| Item | Custo |
|---|---|
| VPS | o que já é pago (único custo fixo relevante) |
| Domínio / site público | R$ 0 (fora de escopo) |
| WhatsApp | R$ 0 (uso manual via wa.me) |
| Gateway de pagamento | R$ 0 (registro manual) |
| VPN | R$ 0 (WireGuard) |
| SMTP | R$ 0 (Postfix local) |
| Backup offsite (B2/R2) | < R$ 1–5 |
| **IA (Claude/Groq)** | **R$ 15–75/mês** conforme volume |
| **Total** | **~R$ 20–100/mês** |

### Otimização de custo de IA

- Usar **Haiku/Groq llama-3.3-70b** para estruturação; modelo forte só para plano.
- Contexto enviado de forma enxuta (só anamnese + últimas 3 versões).
- Configurar teto de gasto na conta do provedor de IA.
- Whisper local elimina custo de transcrição.

---

## 12. Roadmap

| Prioridade | Item | Status |
|---|---|---|
| 🔴 Alta | Backup automático criptografado + teste de restore | Pendente |
| 🔴 Alta | 2FA/autenticação forte no login | Pendente |
| 🟡 Média | Chave de API de IA configurada (Ajustes) | Pendente |
| 🟡 Média | Escalas de desfecho (EVA etc.) + gráficos de evolução | Pendente |
| 🟡 Média | Regras determinísticas de contraindicação (gestação, marcapasso, anticoagulantes) | Pendente |
| 🟡 Média | Certificado digital e-CNPJ para integração NFS-e via API | Pendente |
| 🟡 Média | Gateway de pagamento (Asaas/Mercado Pago) | Pendente |
| 🟢 Baixa | Relatórios anuais / exportação contábil | Pendente |
| ⚪ Futuro | Site público / WhatsApp Cloud API | Não planejado |

---

## 13. Decisões de projeto

- **Sem site público e sem WhatsApp API** — ferramenta interna do profissional; comunicação com pacientes é manual.
- **IA como copiloto, não decisor** — diagnóstico e conduta sempre revisados e assinados pelo profissional.
- **Providers intercambiáveis** — Claude e Groq prontos; adicionar novos = 1 classe em `ia/providers.py`.
- **Monolito Django** — simples de manter, sem microsserviços.
- **VPS própria + WireGuard** — controle total dos dados, sem depender de SaaS.
- **SMTP local** — envio de documentos sem custo ou dependência externa.

---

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

## Licença

Todos os direitos reservados — uso interno do consultório.
