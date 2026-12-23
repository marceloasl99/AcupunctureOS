<div align="center">

<img src="docs/img/logo.png" alt="AcuOS" width="104">

# AcuOS

**Sistema de gestão completo para consultório de acupuntura**

Agenda · Pacientes · Prontuário com IA · Mapa SVG · Base MTC · 66 Protocolos · Financeiro · Fiscal · Estoque · Custos

![Django](https://img.shields.io/badge/Django-5.x-092E20?logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/Gratuito-para%20uso-success)

**v1.4.0** — Uso exclusivo do profissional · VPS própria · HTTPS via Nginx Proxy Manager ou VPN WireGuard · Dados nunca saem do seu servidor

> 💛 **O AcuOS é gratuito para uso.** Se precisar de ajuda para instalar,
> configurar ou usar o sistema, entre em contato com o desenvolvedor
> (**Marcelo — marceloasl99** no GitHub).

> 🏷️ **Versionamento:** a cada alteração no sistema, o patch é incrementado
> (1.30.1 → 1.30.2 → 1.30.3 → …). A versão aparece no rodapé da tela de login
> e neste README.

</div>

---

## 📋 Sumário

- [✨ O que o sistema faz](#-o-que-o-sistema-faz)
- [🏗️ Stack e arquitetura](#️-stack-e-arquitetura)
- [🔐 Como acessar](#-como-acessar)
- [🖥️ Tour pelas telas](#️-tour-pelas-telas)
- [🤖 Como a IA trabalha](#-como-a-ia-trabalha)
- [🧾 Fiscal: recibos e NFS-e](#-fiscal-recibos-e-nfse)
- [📧 E-mail (SMTP local)](#-e-mail-smtp-local)
- [🛡️ Segurança e LGPD](#️-segurança-e-lgpd)
- [⚙️ Operação do servidor](#️-operação-do-servidor)
- [🔧 Variáveis de ambiente](#-variáveis-de-ambiente)
- [💰 Custos](#-custos)
- [🗺️ Roadmap](#️-roadmap)
- [📐 Decisões de projeto](#-decisões-de-projeto)
- [📸 Capturas de tela](#-capturas-de-tela)

---

## ✨ O que o sistema faz

| Área | O que resolve |
|---|---|
| 📅 **Agenda** | Calendário visual (dia/semana/mês) estilo Google Calendar, **séries recorrentes semanais com `serie_id` e cancelamento em lote**, **bloqueio de horário (`is_bloqueio`)**, **modo domicílio com rota**, **lista de espera / encaixes**, expediente configurável, duração real dos atendimentos e ficha do paciente ao vivo no formulário |
| 👥 **Pacientes** | Cadastro completo com ID único (`PAC-0001`), **checklist de segurança** (gestante, anticoagulante, marcapasso, alertas), busca ao vivo sem acentos, paginação, telefone compartilhável entre familiares, **anexos clínicos criptografados**, **exportação LGPD (art. 18)**, **prontuário completo em PDF**, pacotes/planos e **cobranças pendentes** |
| 📋 **Prontuário** | Anamnese inicial/retorno guiada, **pré-anamnese externa opcional (desligada por padrão)**, **gravador de áudio universal com 3 opções** (navegador com fallback WAV 16 kHz, upload `capture="microphone"` no celular, texto manual), **timer de retenção de agulhas**, **chips Língua & Pulso MTC**, **mapa anatômico SVG grande sincronizado com o Plano IA** (dropdown por meridiano, ponto customizado + clicar no mapa, cautela gestacional, **Salvar/Confirmar pontos sem fechar**), **tabela compacta de insumos + Salvar tudo (sem encerrar)**, **repetir última sessão**, **regras determinísticas de contraindicação MTC**, **Declaração e Orientações pós-sessão em PDF** e **EVA de dor** |
| 📚 **Protocolos MTC** | Biblioteca em **3 abas separadas**: **📍 Sistêmica — Agulhas & Moxa (56 padrões em 9 categorias)** com filtros *Só Agulhas (32)* / *Com Moxa (19)* / *Só Moxabustão (2)* / *Com Ventosa (8)*, **👂 Auriculoterapia (10 padrões exclusivos)** e **⭐ Meus Protocolos (customizados)** — chips clicáveis, modal SVG e plotagem direta no atendimento |
| 📖 **Base de Conhecimento MTC** | Manual técnico em português com **5 abas interativas**: **Mapas Anatômicos** (5 ângulos + protocolos relacionados + Copiar), **Lista de Pontos** (132 pontos, **127 fichas completas**, expansão inline + tabela Cun), **5 Elementos (Wu Xing + Shu Antigos)**, **Teoria Básica MTC** (Relógio 24h com hora atual, **Mu/Shu/Yuan**, **10 Combinações Clássicas**, 8 Vasos, 8 Influentes, Segurança) e **Auriculoterapia** (34 pontos, busca instantânea, zonas e **8 protocolos rápidos**) |
| 🤖 **IA copiloto** | Transcrição de áudio (Whisper local ou API), estruturação de anamnese, planos de tratamento e ajustes pós-sessão — **sempre com aprovação humana** e **`AIRun.output` criptografado em repouso** |
| 💵 **Financeiro** | **6 abas** (Resumo/Transações/Custos fixos/Insumos/Planos/**Indicadores BI**), **lançamento mensal idempotente de custos fixos**, **break-even e meta mensal no BI**, **controle de validade de pacotes**, taxas e impostos provisionados, **link de pagamento automático via API** e **webhooks de confirmação** (Asaas/Mercado Pago/Stripe) |
| 🧾 **Fiscal** | Recibo em PDF automático, NFS-e (rascunho + **adaptador DPS/e-CNPJ A1** em simulação local), registro oficial, cancelamento guiado, envio por e-mail e **📒 Resumo contábil** com **exportação CSV (Excel)**, **Pacote Contador `.zip`** e impressão |
| 🔐 **Segurança** | **2FA (TOTP RFC 6238)** + 8 códigos de recuperação, **rate limit no login** (5 falhas/15 min → 429), **assets locais (zero CDN)** e criptografia Fernet em repouso |
| 📦 **Estoque** | Materiais de consumo com **previsão de zeragem e último dia para pedir**, categorias e **custo estimado por sessão/paciente** |
| 💰 **Custos** | Painel único de custos fixos rateados por sessão + insumos + deslocamento a domicílio |
| 💬 **Comunicação** | Templates de WhatsApp (confirmação, lembrete, retorno, pagamento) com links `wa.me` prontos, **régua de retorno**, **lembretes do dia**, **WhatsApp Cloud API** (webhook + bot interativo + inbox de mensagens) |
| 📱 **Mobile & UX** | Design system `acuos.css`, **Dark Mode**, **busca global `Ctrl+K`**, **Mobile Top App Bar + PWA**, atendimento em abas no celular, agenda em lista mobile, navegação inferior fixa e painel **Ajustes → 🩺 Sistema** |

> 🎯 **Princípio central:** a IA é copiloto, não decisora. Nenhuma sugestão entra no prontuário sem aprovação e assinatura do profissional.

---

## 🏗️ Stack e arquitetura

| Camada | Tecnologia |
|---|---|
| Backend | Python + Django 5.x |
| Banco de dados | PostgreSQL 16 |
| Fila de tarefas | django-q2 (`qcluster`) — jobs de IA e tarefas agendadas |
| Frontend | Templates Django + HTMX + Bootstrap 5 |
| IA — LLM | Providers intercambiáveis: **Claude · Groq · OpenRouter · OpenAI · NVIDIA NIM · Ollama (local)** — múltiplas chaves por provedor com failover automático |
| IA — Transcrição | **faster-whisper local** (CPU, sem API) ou **Groq Whisper** |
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

| Container | Função |
|---|---|
| **web** | Aplicação Django servida por gunicorn |
| **worker** | `qcluster` — transcrição, estruturação de anamnese, planos, expurgo de áudio e auto-encerramento de atendimentos |
| **db** | PostgreSQL 16 com tuning para VPS pequena |
| **Postfix** (host) | Recebe do gateway Docker `172.18.0.1:25` e entrega e-mails direto, sem serviço externo |

📦 Volumes Docker: `pgdata` (banco) · `media` (áudios, anexos, PDFs, modelos Whisper)

---

## 🔐 Como acessar

- **URL:** `https://<seu-dominio>` (atrás do **Nginx Proxy Manager** com SSL Let's Encrypt, **Force SSL** e **Access List** — senha extra exclusiva do profissional antes do login + 2FA). Acesso interno opcional: `http://<ip-do-servidor>:8000`.
- **Configuração no NPM (aba *Advanced*):** `client_max_body_size 30m; proxy_read_timeout 180s; proxy_send_timeout 180s;` (necessário para áudios até 25 MB e Whisper local).
- **Variáveis `.env` ao publicar no NPM:** `HTTPS_ONLY=1`, `ALLOWED_HOSTS=seu-dominio.com,10.0.0.121,localhost`, `CSRF_TRUSTED_ORIGINS=https://seu-dominio.com`.
- **Login:** `/accounts/login/` — autenticação obrigatória em **todas** as telas.
- **Conta do proprietário:** usuário `admin`. Para trocar a senha:

  ```bash
  cd /opt/acuos
  docker compose exec web python manage.py changepassword admin
  ```

- **Sessão:** expira após 10 horas de uso.
- 🔑 A tela de login mostra o comando de recuperação de senha via SSH em fonte pequena e o rodapé *"AcuOS v1.4.0 — Todos os direitos reservados"*.

---

## 🖥️ Tour pelas telas

### 📊 4.1 Dashboard (`/`)

A tela inicial responde *"o que preciso fazer agora?"*:

- **Cards de totais** — consultas na semana, hoje, total de pacientes, mensagens pendentes.
- **Hoje** — tabela com hora, paciente (badge de pacote `usadas/total`), local, status colorido, pagamento e botão **Atender**.
- **Resto da semana** — tabela agrupada por dia com os mesmos dados.
- **▶ Iniciar atendimento** — seletor de paciente (próximos da agenda, qualquer paciente ou cadastrar novo) que já abre a sessão.
- **Banner de atendimento aberto** — aviso no topo quando há sessão em aberto, com opção de encerrar.
- **Lembretes para amanhã** — consultas do dia seguinte com botão 💬 que abre o WhatsApp com a mensagem pronta.
- **Barra lateral** (em todas as telas) — widgets: consultas de hoje, total a receber, **pacientes para reativar** (sem sessão há `RETORNO_DIAS`, padrão 30, com link wa.me), pacotes acabando (≤2 sessões), **estoque para repor** e resumo geral.
- **Indicadores de processamento** — badges "🤖 IA processando…" (roxo) e "🎙️ Whisper transcrevendo…" (âmbar) acendem no menu enquanto tasks rodam no worker, atualizados a cada 3s.

### 📅 4.2 Agenda (`/agenda/`)

Calendário visual estilo Google Calendar, com três visões:

| Visão | O que mostra |
|---|---|
| **Semana** (padrão) | Grade de dias × horário; blocos com altura proporcional à duração real |
| **Dia** | Mesma grade em coluna única |
| **Mês** | Grade completa de 42 dias ocupando a tela toda — **todos** os agendamentos visíveis, dias passados em cinza, hoje em destaque |

**Navegação:** `‹ Anterior` / `Próximo ›` conforme a visão; **Hoje** volta à data atual; as abas preservam a data ao trocar.

🎨 **Cores por status:**

| Cor | Status |
|---|---|
| 🔵 Azul | Agendado |
| 🟢 Verde | Confirmado |
| 🟡 Âmbar | Em atendimento |
| ⚪ Cinza | Concluído |
| 🔴 Vermelho | Faltou |
| ⬜ Cinza riscado | Cancelado |
| 🟣 Roxo | Remarcado |

⚙️ **Configurações** (Ajustes → Preferências): `AGENDA_HORA_INI`/`AGENDA_HORA_FIM` (janela do grid) e `AGENDA_MOSTRAR_FDS` (fim de semana sim/não).

📝 **Formulário de agendamento** — 2 colunas:

- **Esquerda:** paciente (select `PAC-XXXX — Nome` ou nome livre), data/hora com duração calculada, local (**consultório / domicílio / online**), status, valor, vínculo a pacote e observações.
- **🔁 Recorrência:** campo *"Repetir semanalmente"* gera a série inteira de uma vez (cada ocorrência é um agendamento normal; conflitos são pulados com aviso).
- **Direita:** cartão do paciente ao vivo — ID, idade, telefone, sessões, pacote com progresso, pagamento e próxima consulta.
- Atalhos: `?data=AAAA-MM-DD` e `?patient=<id>` pré-preenchem o formulário.

### 👥 4.3 Pacientes (`/pacientes/`)

- **🔍 Busca ao vivo** — filtra na hora (HTMX), ignorando acentos e pontuação; telefone compara só dígitos.
- **Filtros combináveis:** pagamento, pacote e ordenação.
- **ID único** `PAC-0001`… em lista, ficha e selects.
- **⚠️ Checklist de segurança** — gestante, anticoagulante, marcapasso e alertas livres viram banner vermelho na ficha e no atendimento, e ícone ⚠ na lista.
- **Tabela enriquecida:** sessões, pacote (`2/10 · faltam 8` + barra), próxima consulta, pagamento e cadastro.
- **Ficha do paciente** — dados completos (endereço fiscal), consentimento LGPD, sessões com **EVA e gráfico de evolução da dor**, planos, transações, documentos fiscais, **card de custo estimado** e atalhos de WhatsApp.

### 📋 4.4 Prontuário e atendimento

#### Anamnese

Dois roteiros guiados passo a passo:

- **Inicial** — 5 seções: queixa principal, história, saúde geral/segurança, sinais MTC, observação do profissional.
- **Retorno** — 4 seções curtas: evolução, rotina/sinais, mudanças de saúde, observação.

O wizard salva campo a campo (nada se perde) e aceita **áudio ou texto em paralelo**.

#### 📝 Notas rápidas

Caixa retrátil na anamnese e no atendimento:

- **Autosave a cada 15s** + ao fechar a aba e antes de enviar formulários.
- No atendimento, rascunho local anexável ao campo subjetivo; formulário inteiro com restauração de rascunho.

#### 🎙️ Sessão de atendimento (`AtendimentoAberto`)

1. **Dashboard → "▶ Iniciar atendimento"** → paciente: próximos da agenda, qualquer um ou cadastrar novo.
2. Sessão abre com número (`Sessão nº X`), paciente e agendamento vinculados.
3. Se houver **outro atendimento aberto**, o sistema avisa e oferece fechar ou manter ambos.
4. Durante: notas rápidas, áudio, plano vigente, **EVA de dor (0–10)** e decisão do profissional.
5. **Encerramento:**
   - ✅ **Salvar e encerrar** — registra `SessionNote`, baixa agendamento, consome pacote e enfileira ajuste da IA.
   - 🚪 **Encerrar sem salvar** — fecha sem registro.
   - ⏱️ **Automático** — 2h sem atividade → worker fecha sozinho. Ping a cada 60s mantém viva só com a aba visível.

#### 🧠 Planos de tratamento e IA

- Plano vigente: hipóteses MTC, princípio de tratamento, pontos com justificativa e alertas.
- Decisão do profissional: **seguiu o plano** / **ajustou** / **improvisou** (justificativa obrigatória nos dois últimos).
- Após cada sessão, a IA propõe ajuste do plano — só vale após aprovação.
- **Revisão do plano:** botões **Aprovar** (direto) e **Pedir ajustes à IA** (campo de instruções → a IA reescreve e gera `versao+1`, mantendo a anterior para comparação). Respostas fora do schema JSON são registradas como erro em vez de gerar plano vazio.
- Todo plano passa por **assinatura humana**.
- **Manual de uso:** página **❓ Ajuda** (`/ajuda/`) no menu — guia detalhado de cada tela e recurso.

### 💵 4.5 Financeiro (`/financeiro/`)

- **Transações** entrada/saída com categoria, método, status (previsto/efetivado/cancelado), taxa e **imposto provisionado** (% configurável sobre entradas).
- **Dashboard mensal:** recebidas, a receber, saídas, saldo, taxas, impostos, sessões sem baixa (baixa em 1 clique) e últimas transações.
- **Extrato** com filtros por tipo, status e mês.
- Integração: atendimento concluído consome pacote; entradas efetivadas são elegíveis para recibo/NFS-e.

### 🧾 4.6 Fiscal (`/fiscal/`)

Gestão completa de recibos e NFS-e — detalhes na [seção 6](#-fiscal-recibos-e-nfse).

### 💬 4.7 Comunicação (`/comunicacao/`)

- Fila de mensagens com link `wa.me` — envio manual pelo WhatsApp.
- **Templates editáveis** em Ajustes → WhatsApp: confirmação, lembrete, retorno e pagamento, com placeholders (`{nome}`, `{data}`, `{hora}`, `{clinica}`, `{assinatura}`, `{link}`) e preview.
- **Régua de retorno** — widget "Para reativar" na barra lateral: pacientes sem sessão há `RETORNO_DIAS` com link wa.me do modelo `MSG_RETORNO`.
- **Lembretes do dia** — card no dashboard com consultas de amanhã e botão 💬 por paciente.

### ⚙️ 4.8 Ajustes (`/core/ajustes/`)

| Aba | Conteúdo |
|---|---|
| **🤖 Provedor de IA** | LLM (Claude/Groq/OpenRouter/OpenAI/NVIDIA/Ollama), múltiplas chaves por provedor com failover, modelos (OpenRouter pode filtrar só :free), teste, ativar/excluir |
| **🎙️ Transcrição** | Provider (Groq ou Whisper local), modelo, status do serviço e uso de disco |
| **💬 WhatsApp** | Número, nome do escritório, assinatura e templates com preview |
| **⚙️ Preferências** | Nome do consultório, expediente, retenção de áudio, imposto provisionado |
| **📊 Consumo e logs** | Histórico de chamadas de IA: status, finalidade, tokens e custo estimado |

> 💾 Todas as configurações ficam no banco (`core.Setting`) — trocar modelo, chave ou preferência **não exige deploy**.

### 📦 4.9 Estoque (`/estoque/`)

Controle de materiais de consumo (agulhas, moxa, álcool, papel para a maca, luvas, algodão, ventosas…):

- **Cadastro:** nome, **categoria**, unidade, estoque atual, consumo médio semanal, **uso por sessão**, estoque mínimo, fornecedor, prazo de entrega e custo unitário.
- **Categorias** com filtro rápido + linhas compactas.
- **🔮 Previsão de reposição:** dias até zerar, data de zeragem e **último dia para pedir** (zeragem − prazo de entrega).
- **Status:** `ok` / `atenção` / `comprar já` / `zerado` / `sem consumo`.
- **Movimentações:** entrada, saída e ajuste — cada uma atualiza o saldo.
- **Widget lateral:** "Estoque p/ repor" aparece em todas as telas quando necessário.

#### 💰 Painel de custos (`/estoque/custos/`)

Visão única do que compõe o preço de uma sessão:

- **Custos fixos mensais** (aluguel, luz, internet…) — rateados entre as sessões do mês. A média de sessões/mês vem do histórico real (90 dias) e pode ser fixada manualmente.
- **Custos por domicílio** (deslocamento) — somados **somente** quando o atendimento é a domicílio.
- **Insumos** — detalhamento do custo de materiais por sessão.
- Imposto provisionado exibido como referência (incide sobre o valor cobrado, não sobre o custo).

#### 🧮 Custo estimado na ficha do paciente

Card "Custo estimado por sessão" com breakdown: **insumos + rateio de fixos (+ deslocamento se domicílio)**, custo do pacote restante e **override manual** por paciente (campo *custo por sessão* em Ajustar) para casos variáveis.

---

## 🤖 Como a IA trabalha

### 🎙️ 5.1 Transcrição e estruturação

1. O profissional grava ou digita o áudio da consulta.
2. **Whisper transcreve** — faster-whisper local (CPU) ou API Groq.
3. O **LLM estrutura** em JSON, **mesclando** com o já preenchido — a IA nunca apaga respostas do profissional.
4. O prompt corrige erros de reconhecimento de fala **sem inventar dados**.

### 🧠 5.2 Plano de tratamento

- `gerar_plano_tratamento` envia anamnese **pseudonimizada** + histórico recente ao LLM.
- Cria `TreatmentPlan` com status `proposto` — só entra no prontuário após aprovação.

### 🔄 5.3 Ajuste pós-sessão

- `gerar_ajuste_pos_sessao` roda automaticamente após cada atendimento.
- Propõe nova versão do plano conforme a evolução — aprovada pelo profissional.

### 🔍 5.4 Auditoria e privacidade

- Toda chamada gera `AIRun`: finalidade, provedor, modelo, tokens e decisão.
- `pseudonimizar_paciente` remove identificadores antes de enviar à API.
- Aba "Consumo e logs" permite revisar cada execução.

### ⚖️ 5.5 Whisper local vs. API

| | 🖥️ Whisper local | ☁️ Groq Whisper (API) |
|---|---|---|
| Custo | R$ 0 | por minuto de áudio |
| Privacidade | áudio não sai do servidor | áudio vai para a Groq |
| Velocidade | mais lento (CPU) | rápido (GPU) |
| Modelo | tiny / **base** (padrão) / small | whisper-large-v3 |

> 📌 O modelo local baixa uma vez para `media/whisper_models` (volume persistente). `base` é o recomendado para a VPS de 3.4 GB — `small` pode estourar a memória.

### 🧹 5.6 Gestão do áudio bruto

Para não encher o disco:

- `AUDIO_APAGAR_APOS_PROCESSAR=1` (padrão) — áudio apagado após transcrever; ficam texto e dados.
- `AUDIO_RETENCAO_DIAS=7` (padrão) — task diária remove áudios processados antigos; **não processados são preservados**.
- Aba Transcrição mostra status do serviço e uso de disco.

---

## 🧾 Fiscal: recibos e NFS-e

### 📜 6.1 Obrigações em São Paulo (resumo)

- **MEI:** NFS-e obrigatória **somente quando o cliente é CNPJ**, emitida pelo **Emissor Nacional** (gov.br/nfse). Para pessoa física, **recibo é suficiente**.
- **Autônomo/Simples:** NFS-e via Ambiente Nacional ou sistema municipal.
- ℹ️ O sistema **não emite a NFS-e automaticamente** — prepara todos os dados e gerencia o ciclo; a emissão oficial acontece no portal gov.br/nfse.

### 🧾 6.2 O que o sistema faz

- **🧾 Recibo automático** — PDF com dados do consultório + dados fiscais do paciente, numeração sequencial (`REC-00001`…), ISS calculado pela alíquota configurável e **QR Code PIX** (padrão BR Code, valor já preenchido) quando a chave PIX está configurada.
- **💳 Emissão a partir de pagamento** — toda entrada efetivada aparece como elegível; um clique gera o documento.
- **✍️ Emissão avulsa** — para valores sem transação vinculada.
- **📧 Envio por e-mail** — PDF anexado via SMTP local.
- **🏛️ NFS-e** — rascunho com payload completo (prestador, tomador, código de serviço, valores, ISS) baixável em JSON.

### 🔄 6.3 Ciclo de vida do documento

```
Recibo:   rascunho → emitido → (cancelado)
NFS-e:    rascunho → emitido → cancelamento_solicitado → cancelado
```

- **"Emitida?"** — registra número oficial, chave de acesso, código de verificação e data.
- **Cancelamento de NFS-e** — 2 etapas: solicitar aqui → cancelar no Emissor Nacional → confirmar aqui.
- **Botão "Portal"** — abre o Emissor Nacional para consulta/cancelamento.

### ⚙️ 6.4 Configuração (`/fiscal/config/`)

Dados do prestador (CNPJ/CPF, endereço, IM), regime tributário, código de serviço (LC 116), alíquota ISS, série RPS, **chave PIX** (gera QR Code no recibo) e SMTP.

> 🔮 **Automação via API:** a API da NFS-e Nacional existe, mas exige **certificado digital e-CNPJ A1** + credenciamento. Com o certificado, a emissão/consulta/cancelamento podem ser 100% automáticos.

---

## 📧 E-mail (SMTP local)

O servidor roda **Postfix** como SMTP próprio:

- Containers enviam para `172.18.0.1:25` (gateway Docker).
- Entrega direta aos destinatários — sem Gmail, SendGrid ou custo extra.
- Restrito a redes locais — **não é open relay**.

⚙️ **Configuração:** ativa por padrão (`EMAIL_HOST=172.18.0.1`, porta 25). Para relay externo (SES, Resend, Gmail), preencha `EMAIL_HOST`/`EMAIL_HOST_USER`/`EMAIL_HOST_PASSWORD` em **Fiscal → Configuração → SMTP**.

> ⚠️ **Entregabilidade:** sem SPF/DKIM/domínio próprio e com PTR padrão do provedor, e-mails podem cair em spam. Melhore registrando um domínio + SPF/DKIM/PTR ou usando relay transacional.

---

## 🛡️ Segurança e LGPD

Documentação completa em **[docs/LGPD.md](docs/LGPD.md)**.

### 🔒 Acesso

- Painel **somente via WireGuard VPN** — sem porta pública.
- Login Django obrigatório em 100% das views.
- Senha com validadores fortes; sessão expira após 10h.
- `.env` e `media/` fora do git.

### 👤 Dados pessoais e sensíveis

- Dados de saúde = **dados sensíveis** (art. 11 LGPD).
- `Consent` registra tipo, versão do texto, timestamp e IP.
- IA recebe dados **pseudonimizados**; `AIRun` audita cada chamada.
- Todo plano/sugestão exige aprovação humana.
- Retenção de prontuário: mínimo **20 anos**.

### 🔐 Criptografia em repouso

Os dados sensíveis são criptografados **no banco de dados** com AES (via Fernet — AES-128-CBC + HMAC-SHA256), de forma transparente: a aplicação criptografa ao salvar e descriptografa ao ler.

**Campos criptografados:**

- **Pacientes:** telefone, e-mail, CPF/CNPJ, nome fiscal, endereço completo, alertas de saúde, observações
- **Prontuário:** payloads de anamnese/sessão, transcrições, sugestões da IA, planos de tratamento (hipótese, pontos, objetivos, alertas, texto)
- **Agenda:** observações de consulta e de pacote, nome de paciente sem cadastro
- **Comunicação:** corpo das mensagens
- **Financeiro:** descrição e observações de lançamentos
- **Fiscal:** discriminação, payload NFS-e, e-mail de destino, observações

**Índice cego de telefone:** como o ciphertext é aleatório (não dá para buscar por `LIKE`), o telefone gera um hash HMAC-SHA256 (`telefone_idx`) que permite unicidade e busca exata sem expor o número.

**Chave mestra — dois níveis, escolha o mais seguro:**

1. **`ACUOS_DADOS_KEY` no `.env`** (recomendado): gere com `python manage.py gerar_chaves` na instalação. A chave fica fora do banco — se o banco vazar, os dados continuam protegidos.
2. **Automática:** sem a env var, o sistema gera uma chave Fernet e a guarda na tabela `Setting` (`DADOS_CHAVE`, marcada como sensível). Funciona out-of-the-box, mas a chave fica no mesmo banco que protege — nível de proteção menor.

⚠️ **Perder a chave = perder os dados.** Sem `ACUOS_DADOS_KEY`, anote a chave gerada por `gerar_chaves` em gerenciador de senhas. Backups feitos **antes** da criptografia contêm dados em claro e continuam restauráveis; backups novos contêm ciphertext + a mesma chave (se a chave for a do banco, o restore já a traz; se for a env var, ela precisa estar no `.env` do servidor restaurado).

```bash
docker compose exec web python manage.py gerar_chaves   # gera ACUOS_DADOS_KEY + senha de backup
docker compose exec web python manage.py criptografar_dados  # migra dados legados p/ ciphertext (one-time)
```

---

## ⚙️ Operação do servidor

### 🚀 Subir / atualizar

```bash
cd /opt/acuos
docker compose up -d --build
```

### 🛠️ Comandos úteis

```bash
docker compose logs -f web                          # logs da aplicação
docker compose exec web python manage.py shell
docker compose exec web python manage.py seed_demo  # dados de demonstração
docker compose exec web python manage.py changepassword admin
docker stats                                        # consumo de recursos
```

### 💾 Backup

Backup **automático e manual** integrado (Ajustes → 💾 Backup):

- **Conteúdo:** dump completo do Postgres (`dump.sql.gz`, schema + dados) + arquivos de mídia (`media.tar.gz`), empacotados em `acuos-backup-<data>.zip`. Modelos de IA (whisper) e caches **nunca** entram no backup — são rebaixados automaticamente
- **Backup simples:** desmarque "Incluir arquivos de mídia" — gera `.zip` de ~40 KB só com os dados (pacientes, agenda, planos, fiscal, financeiro), ideal para envio por e-mail (limite ~25 MB)
- **Manual:** botão "Gerar backup agora" — o `.zip` fica disponível para download na própria aba
- **Automático:** agendamento via django-q — diário ou semanal na hora configurada (padrão: diário às 03:17, fora do pico)
- **Destinos externos (opcionais, combináveis):**
  - **E-mail** — anexo do `.zip` via SMTP (Postfix local ou Gmail/Outlook com app password)
  - **FTP/FTPS** — upload para qualquer servidor FTP (ex.: hospedagem compartilhada, FTP do Google Drive via rclone na ponta)
- **Retenção local:** mantém os últimos N backups (padrão 14) no volume `backups` — os antigos são apagados automaticamente
- **Histórico:** cada execução registra status, tamanho, destinos e erro (se houver) na aba Backup
- **Criptografia do zip (AES-256):** defina "Senha do arquivo .zip" na aba Backup — todo `.zip` gerado (manual, automático, e os enviados por e-mail/FTP) passa a ser criptografado com AES-256 (WinZip AE-2, via `pyzipper`). Sem senha, o zip fica aberto como antes. A senha de restore é a mesma configurada nos Ajustes — guarde-a em gerenciador de senhas: sem ela o backup é irrecuperável.
- **Excluir:** botão 🗑 em cada linha do histórico apaga o `.zip` do servidor e o registro (com confirmação; bloqueado durante restauração em andamento).

⚠️ **Importante:** backup local no mesmo servidor não protege contra perda do servidor — configure **pelo menos um destino externo** (e-mail ou FTP). E-mails têm limite de anexo (~25 MB no Gmail) — para backups grandes prefira FTP ou reduza o intervalo de retenção.

🎯 **RPO alvo:** diário · **RTO alvo:** < 1h · testar restore antes de confiar.

### 📁 Estrutura de pastas

```
/opt/acuos/
├── config/          # settings Django, urls
├── core/            # dashboard, settings, ajustes
├── pacientes/       # cadastro + consentimento LGPD + custo manual
├── agenda/          # agendamentos, pacotes, recorrência
├── prontuario/      # anamnese, sessões, planos, IA
├── financeiro/      # transações, dashboard, extrato
├── fiscal/          # documentos fiscais (recibo/NFS-e)
├── estoque/         # materiais + custos fixos + estimativas
├── comunicacao/     # mensagens + templates WhatsApp
├── ia/              # providers LLM, transcrição, prompts
├── templates/       # templates Django
├── docs/            # documentação (LGPD.md, img/)
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

---

## 🔧 Variáveis de ambiente (`.env`)

| Variável | Uso |
|---|---|
| `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD` | Banco de dados |
| `DATABASE_URL` | Montada automaticamente no compose |
| `ANTHROPIC_API_KEY`, `CLAUDE_MODEL` | Provider Claude |
| `GROQ_API_KEY`, `GROQ_WHISPER_MODEL`, `GROQ_LLM_MODEL` | Provider Groq (LLM + transcrição) |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | Provider OpenRouter |
| `NVIDIA_API_KEY`, `NVIDIA_MODEL` | Provider NVIDIA NIM |
| `IA_KEYS_<PROV>` | JSON com chaves extras por provedor (gerenciado pela tela) |
| `OPENAI_API_KEY`, `OPENAI_MODEL` | Provider OpenAI |
| `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | Provider Ollama local (sem chave) |
| `SITE_WHATSAPP_NUMBER` | Número em links wa.me (legado; preferir `WHATSAPP_NUMERO`) |
| `ALLOWED_HOSTS` | Hosts permitidos |
| `DEBUG` | `0` em produção |
| `ACUOS_DADOS_KEY` | Chave mestra Fernet p/ criptografia em repouso (gerar com `gerar_chaves`; sem ela usa chave automática no banco) |
| `BACKUP_SENHA` | Senha AES-256 do `.zip` de backup (alternativa ao campo nos Ajustes; em branco = zip aberto) |

🔑 Chaves de API e preferências também são gerenciáveis pela tela de **Ajustes**, sem alterar `.env`.

---

## 💰 Custos

| Item | Custo |
|---|---|
| 🖥️ VPS | o que já é pago (único custo fixo relevante) |
| 🌐 Domínio / site público | R$ 0 (fora de escopo) |
| 💬 WhatsApp | R$ 0 (uso manual via wa.me) |
| 💳 Gateway de pagamento | R$ 0 (registro manual) |
| 🔐 VPN | R$ 0 (WireGuard) |
| 📧 SMTP | R$ 0 (Postfix local) |
| 💾 Backup offsite (B2/R2) | < R$ 1–5 |
| 🤖 IA (Claude/Groq) | **R$ 15–75/mês** conforme volume |
| **Total** | **~R$ 20–100/mês** |

### 💡 Otimização de custo de IA

- Usar **Haiku/Groq llama-3.3-70b** para estruturação; modelo forte só para plano.
- Contexto enxuto (só anamnese + últimas 3 versões).
- Teto de gasto na conta do provedor de IA.
- Whisper local elimina custo de transcrição.

---

## 🗺️ Roadmap

| Prioridade | Item | Status |
|---|---|---|
| ✅ | EVA por sessão + gráficos de evolução | **Feito** |
| ✅ | Checklist de segurança (gestante, anticoagulante, marcapasso) | **Feito** |
| ✅ | Régua de retorno + lembretes do dia (wa.me) | **Feito** |
| ✅ | Agenda recorrente semanal | **Feito** |
| ✅ | Estoque com previsão + painel de custos + custo por paciente | **Feito** |
| ✅ | Backup automático criptografado (zip AES-256) + retenção 30d/mensal + restore testado | **Feito** |
| ✅ | Criptografia de dados sensíveis em repouso (Fernet + índice cego) | **Feito** |
| ✅ | Financeiro com abas (custos fixos, insumos c/ compra integrada) | **Feito** |
| ✅ | WhatsApp Cloud API oficial — webhook, bot menu interativo, inbox c/ urgentes | **Feito** (inativo até configurar na Meta) |
| ✅ | Chave de API de IA configurada (Ajustes) | **Feito** |
| ✅ | Pacotes/planos de sessões — modelos no Financeiro, compra na ficha, consumo com baixa manual no atendimento | **Feito** |
| ✅ | Baixa financeira manual por atendimento (modal Finalizar: avulsa/pacote/convênio/cortesia) + pendências | **Feito** |
| ✅ | Insumos por sessão com equivalência "usos → estoque" e configuração em Ajustes | **Feito** |
| ✅ | Link de pagamento automático via API (Asaas/Mercado Pago/Stripe) no agendamento | **Feito** |
| ✅ | 2FA (TOTP RFC 6238) + códigos de recuperação + rate limit no login | **Feito** (`v1.31.0`) |
| ✅ | Regras determinísticas de contraindicação MTC (gestação, marcapasso, anticoagulante) | **Feito** (`v1.31.0`) |
| ✅ | Gateway de pagamento — webhook de confirmação (Asaas/MP/Stripe) → baixa automática + taxa real | **Feito** (`v1.31.0`) |
| ✅ | Exportação contábil CSV (Livro Caixa / Balancete) + modo imprimível | **Feito** (`v1.31.0`) |
| ✅ | Exportação LGPD (art. 18) + anexos clínicos cifrados + `AIRun.output` criptografado | **Feito** (`v1.31.0`) |
| ✅ | Mapa corporal / auriculoterapia SVG + PDF pós-sessão + lista de espera + BI | **Feito** (`v1.31.0`) |
| ✅ | Assets locais em `static/vendor/` (zero CDN externo) | **Feito** (`v1.31.0`) |
| ✅ | Design System `acuos.css`, Dark Mode, busca global `Ctrl+K`, Mobile Top App Bar & PWA | **Feito** (`v1.32.0`) |
| ✅ | Áudio 3 opções (gravar/upload/texto), timer de agulhas, chips Língua & Pulso MTC, Protocolos, repetir sessão | **Feito** (`v1.32.0`) |
| ✅ | Declaração & Prontuário PDF, bloqueio de agenda, modo domicílio (rota), lançar custos fixos, break-even/meta BI, Pacote Contador `.zip`, `Ajustes → Sistema` | **Feito** (`v1.32.0`) |
| ✅ | Hardening interno (pré-anamnese externa desligada por padrão) + tasks worker blindadas | **Feito** (`v1.32.0`) |
| ✅ | Pronto para **Nginx Proxy Manager (HTTPS Force SSL + Access List)** (`HTTPS_ONLY=1`, `robots.txt`, `noindex`, manifest `use-credentials`) + motor universal de áudio (`MediaRecorder` + fallback WAV 16 kHz) compatível com macOS/Windows (Chrome, Safari, Firefox, Edge) | **Feito** (`v1.32.1`) |
| ✅ | Rebrand completo para **AcuOS** + novo logo vetorial (Wu Xing + agulha + ponto Qi), **Mapa Anatômico SVG grande sincronizado com o Plano IA** (Salvar/Confirmar pontos sem fechar), **tabela compacta de Insumos + Salvar tudo sem encerrar**, **Base de Conhecimento MTC em 5 abas** (+ Auriculoterapia) e **44 Protocolos Clássicos da MTC** em 2 partes | **Feito** (`v1.33.0`) |
| ✅ | **66 Protocolos MTC separados** (**56 Sistêmica Agulhas/Moxa em 9 categorias** + **10 Auriculoterapia** + **Meus Protocolos** em 3 abas, filtros de técnica, chips clicáveis, modal SVG só orelha e filtro no atendimento) + **Base MTC enriquecida** (127/132 fichas completas, deep-links, expansão inline, Relógio 24h ao vivo, Mu/Shu/Yuan, 10 Combinações Clássicas, busca auricular e 8 protocolos rápidos) + segurança gestacional auricular | **Feito** (`v1.4.0`) |
| 🟡 Média | Certificado digital e-CNPJ A1 → transmissão oficial NFS-e 100% via API | Adaptador DPS + validador `.pfx` prontos em modo simulação; falta certificado A1 real |
| ⚪ Futuro | Site público para pacientes | Não planejado |

---

## 📐 Decisões de projeto

- **🚫 Sem site público** — ferramenta interna; WhatsApp usa só a Cloud API oficial (inativa por padrão, custo zero — ver Ajuda).
- **🤝 IA como copiloto, não decisor** — diagnóstico e conduta sempre revisados e assinados pelo profissional.
- **🔌 Providers intercambiáveis** — Claude e Groq prontos; novo provider = 1 classe em `ia/providers.py`.
- **🏛️ Monolito Django** — simples de manter, sem microsserviços.
- **🖥️ VPS própria + WireGuard** — controle total dos dados, sem depender de SaaS.
- **📧 SMTP local** — envio de documentos sem custo ou dependência externa.
- **🧮 Custo por sessão transparente** — insumos + rateio de fixos + domicílio visíveis na ficha de cada paciente.

---

### 📚 Categorias da Biblioteca de Protocolos MTC (66 padrões clássicos)

Separada em **3 abas** (`/prontuario/protocolos/`) — sem misturar auriculoterapia com agulhas ou moxa:

| Aba / Categoria | Qtd | Principais condições / recursos |
|---|---:|---|
| 📍 **Emocional, Shen & Sono** | 8 | Ansiedade, pânico/crise aguda, insônias (C–BP e C–R), Quatro Portões, depressão, burnout, foco/memória |
| 📍 **Dor & Musculoesquelético** | 13 | Lombalgias (crônica/aguda), ciática, piriforme, dorsalgia torácica, cervicalgia/torcicolo, ATM/bruxismo, ombro, epicondilite/túnel do carpo, joelho, entorse/Aquiles, fascite plantar/esporão, fibromialgia |
| 📍 **Cefaleias & Neurologia** | 7 | Enxaqueca temporal (Shaoyang), frontal/sinusite, occipital/tensional, vértex, paralisia de Bell, neuralgia do trigêmeo, neuropatia/formigamento |
| 📍 **Respiratório & Imunidade** | 5 | Resfriado inicial (Vento-Frio), rinite/sinusite, asma/tosse crônica, tosse com mucosidade, imunidade (Wei Qi) |
| 📍 **Digestivo & Metabólico** | 7 | Gastrite/refluxo, náusea/enjoo (seguro gestação), digestão lenta, constipação, SII, umidade/retenção hídrica e *moxabustão p/ frio abdominal* |
| 📍 **Saúde da Mulher & Ginecologia** | 7 | TPM, dismenorreia, fertilidade/ciclo, climatério/fogachos, suporte seguro na gestação, preparo natural p/ parto (≥39 sem. c/ liberação obstétrica) e fadiga pós-parto |
| 📍 **Cardiovascular & Vitalidade** | 4 | Hipertensão (suporte), palpitações funcionais, tontura/vertigem e zumbido |
| 📍 **Dermatologia & Alergias** | 2 | Urticária/eczema/prurido e acne/umidade-calor |
| 📍 **Urologia & Energia Vital** | 3 | Cistite recorrente, fadiga/baixa libido (def. Yang do Rim) e *moxabustão preventiva & longevidade* |
| **Subtotal — Sistêmica (Agulhas & Moxa)** | **56** | Filtros: **Só Agulhas (32)** · **Com Moxa (19)** · **Só Moxabustão (2)** · **Com Ventosa (8)** |
| 👂 **Auriculoterapia** *(aba exclusiva)* | **10** | Ansiedade/Insônia, Crise de Ansiedade, Lombalgia/Ciática, Cervicalgia/Enxaqueca, ATM/Bruxismo, Digestão/Apetite, Tabagismo (NADA), TPM/Cólica/Climatério, Rinite/Alergia/Imunidade, Ombro/Joelho |
| **Total de Protocolos Clássicos** | **66** | + aba **⭐ Meus Protocolos (Customizados)** com filtro por modalidade e clonagem em 1 clique |

---

## 📸 Capturas de tela (todas as páginas)

> ⚠️ **Aviso de privacidade:** Todos os dados exibidos nas capturas de tela (nomes, telefones, agendamentos, prontuários, valores, mensagens e documentos fiscais) são **100% fictícios e gerados com IA**, apenas para demonstração. Nenhum dado real de paciente ou pessoa é exibido.

> Capturas atualizadas diretamente do sistema rodando em **v1.4.0** (Desktop `1440×900` Light/Dark Mode e Mobile `390×844`, assets locais sem CDN, marca **AcuOS** e logo vetorial).

### 🔐 Acesso e início

#### 1. Login (`/accounts/login/`)
Tela de autenticação obrigatória para 100% do painel (acessível via HTTPS + Access List no Nginx Proxy Manager ou VPN WireGuard), com novo logo **AcuOS**, validação de senha forte, proteção contra força bruta (**rate limit: 5 falhas em 15 min → HTTP 429**), comando de recuperação via SSH e rodapé de versão (`v1.4.0`).

![Login](docs/img/login.png)

#### 2. Dashboard (`/`)
Central operacional do dia: banner de atendimento em aberto, **hero card Próximo atendimento** (1 clique para Atender, Confirmar, WhatsApp, 🗺️ Rota em domicílio ou Faltou), **Pendências acionáveis** (sessões sem baixa e planos propostos pela IA), cards de totais, tabelas de **Hoje** e do **Resto da semana**, **Lembretes para amanhã**, **busca global `Ctrl+K`** na barra lateral e alternador **Dark Mode**.

![Dashboard](docs/img/dashboard.png)

#### 3. Dashboard — Modo Escuro / Dark Mode (`/`)
Tema escuro completo via `acuos.css` e `[data-bs-theme="dark"]` com preferência salva em `localStorage`, mantendo contraste adequado em tabelas, cards, badges e barra lateral.

![Dashboard Dark Mode](docs/img/dashboard_dark.png)

#### 4. Versão Mobile / PWA (`390×844`)
Interface otimizada para uso no celular com **Mobile Top App Bar** (indicadores ao vivo IA/Whisper, busca 🔍, tema `🌙/☀️` e atalho `+`), cards compactos e barra de navegação inferior fixa com badge de mensagens pendentes.

![Dashboard Mobile](docs/img/mobile_dashboard.png)

---

### 📅 Agenda

#### 5. Agenda — visão Semana (`/agenda/`)
Grade semanal estilo Google Calendar com blocos proporcionais à duração real, **clique em horários vazios**, botão **🚫 Bloquear** horário, link **🗺️ Rota** para atendimentos em domicílio, cores por status, atalho **⏳ Espera** e botão **+ Agendar**.

![Agenda semana](docs/img/agenda.png)

#### 6. Agenda — visão Mês (`/agenda/?view=mes`)
Calendário mensal completo (42 dias) ocupando a tela toda, dias passados esmaecidos, destaque do dia atual (`hoje`) e todos os agendamentos visíveis por dia.

![Agenda mês](docs/img/agenda_mes.png)

#### 7. Formulário de agendamento (`/agenda/novo/` e `/agenda/<id>/editar/`)
Layout em duas colunas com inputs padronizados em Bootstrap (`datetime-local` preservado na edição e campos de texto compactos): seleção de paciente ou nome livre, data/hora com cálculo automático de duração, local (consultório/domicílio/online), valor, **pacote filtrado pelo paciente selecionado** (com trava de consistência), **séries recorrentes semanais** (com card para **cancelar futuras da série** na edição) e card lateral com resumo ao vivo do paciente.

![Formulário de agendamento](docs/img/agenda_form.png)

#### 8. Lista de espera e encaixes (`/agenda/lista-espera/`)
Fila de pacientes aguardando desistência ou abertura de horário, com turno e dias preferenciais, observações criptografadas, botão rápido **Agendar**, ações para marcar como encaixado/remover e histórico recente.

![Lista de espera](docs/img/agenda_lista_espera.png)

---

### 👥 Pacientes e prontuário

#### 9. Lista de pacientes (`/pacientes/`)
Busca ao vivo sem acentos (HTMX, sem botão redundante), código único (`PAC-0001`), filtros combináveis (pagamento, pacote, ordenação), **paginação (25/pág.)**, alerta visual `⚠` para restrições clínicas, progresso de pacote e situação financeira.

![Pacientes](docs/img/pacientes.png)

#### 10. Ficha do paciente (`/pacientes/<id>/`)
Prontuário completo: banner vermelho de **alertas de segurança** (gestante, anticoagulante, marcapasso, alertas livres), botões rápidos (**⬇ LGPD**, **📋 Prontuário PDF**, Agendar, Atender, Anamnese, Retorno, Evolução — com **pré-anamnese externa** exibida apenas se ativada em `Ajustes → Sistema`), atalhos de WhatsApp, linha do tempo, **gráfico de evolução da dor (EVA)**, evoluções com **📄 Orientações PDF** e **🕒 Declaração PDF**, planos de tratamento, dados fiscais, pacotes com progresso/validade, financeiro, **custo estimado por sessão**, consentimentos, **📎 anexos clínicos criptografados (Fernet)** e observações.

![Ficha do paciente](docs/img/paciente.png)

#### 11. Tela de atendimento (`/prontuario/paciente/<id>/atender/`)
Fluxo clínico completo em uma tela (com **abas no mobile**: Evolução / Plano IA / Insumos e barra inferior fixa com **`💾 Salvar`** e **`💰 Finalizar`**): banner de sessão aberta, alertas de segurança, plano sugerido pela IA, **notas rápidas com autosave**, **gravador de áudio universal com 3 opções** (gravação direta cross-browser com fallback PCM WAV 16 kHz, upload `capture="microphone"` no celular e texto manual), **timer de retenção de agulhas** (15/20/30 min + alerta sonoro), **chips de Língua & Pulso MTC**, **seletor de Protocolos separado por tipo** (*Sistêmica/Agulhas*, *Com Moxa*, *Auriculoterapia*) com busca instantânea (**66 clássicos + customizados**) e **Repetir última sessão**, comparador das últimas 3 sessões, evolução SOAP + EVA de dor, **🗺️ Mapa Anatômico SVG grande sincronizado com o Plano IA** (vistas Anterior/Posterior/Auricular + tela cheia, busca/dropdown por meridiano, ponto customizado + clicar no mapa, **Salvar/Confirmar pontos sem fechar**), **tabela compacta e alinhada de insumos utilizados**, botão **`💾 Salvar tudo (sem encerrar)`** (rascunho cifrado sem baixar estoque) e modal **💰 Finalizar atendimento**.

![Tela de atendimento](docs/img/atendimento.png)

#### 12. Plano de tratamento e validação MTC (`/prontuario/plano/<id>/`)
Visualização detalhada do plano proposto pela IA (hipóteses MTC, princípio terapêutico, tabela de pontos/funções/técnicas, objetivos e texto completo), com **verificação determinística de contraindicações MTC** no topo (gestação, marcapasso/eletroacupuntura e anticoagulante/sangria), exigindo confirmação clínica explícita antes de aprovar alertas críticos, além do fluxo **Pedir ajustes à IA** (gera `versao+1`).

![Plano de tratamento](docs/img/prontuario_plano.png)

#### 13. Biblioteca de protocolos MTC — Sistêmica (`/prontuario/protocolos/?aba=sistemicos`)
Organizada em **3 abas separadas**: **📍 Sistêmica — Agulhas & Moxa (56 padrões em 9 categorias)** com filtros de técnica (*Só Agulhas 32*, *Com Moxa 19*, *Só Moxabustão 2*, *Com Ventosa 8*), chips clicáveis de categoria e de pontos (abrem direto na Base MTC), alternância **Grade / Lista compacta**, filtro **Seguros na gestação**, modal **🗺️ Mapa SVG** e clonagem em 1 clique (**📋 Copiar p/ meus**).

![Biblioteca de protocolos MTC — Sistêmica](docs/img/protocolos.png)

#### 14. Biblioteca de protocolos MTC — Auriculoterapia (`/prontuario/protocolos/?aba=auriculo`)
Aba exclusiva com **10 protocolos auriculares puros** (sementes, esferas ou agulhas semipermanentes), alerta automático de cautela gestacional (`Aur-Shenmen`, `Aur-Endócrino`, `Aur-Sacro`), busca própria, atalho para o Atlas Auricular (34 pontos) e botão **🗺️ Mapa da Orelha** (exibe somente o SVG da orelha).

![Biblioteca de protocolos MTC — Auriculoterapia](docs/img/protocolos_auriculo.png)

#### 15. Base de Conhecimento MTC — Mapas Anatômicos (`/prontuario/base-mtc/?aba=mapas`)
Seção técnica em português com **5 ângulos anatômicos** (Anterior, Posterior, Lateral, Zoom Cabeça/Face e Zoom Mão & Pé), busca, botão limpar, filtro por meridiano/elemento/gestação, deep-link (`?ponto=E36`) e ficha clínica detalhada (**127/132 fichas completas**) com botão **📋 Copiar** e lista de **protocolos que usam o ponto**.

![Base MTC — Mapas Anatômicos](docs/img/base_mtc_mapas.png)

#### 16. Base de Conhecimento MTC — 5 Elementos (`/prontuario/base-mtc/?aba=elementos`)
Diagrama interativo **Wu Xing** com os ciclos **Sheng** (geração) e **Ke** (controle), correspondências Zang-Fu, emoções, estações, pontos-chave clicáveis direto para o mapa e tabela dos **5 Pontos Shu Antigos**.

![Base MTC — 5 Elementos](docs/img/base_mtc_elementos.png)

#### 17. Base de Conhecimento MTC — Teoria Básica MTC (`/prontuario/base-mtc/?aba=teoria`)
Navegação rápida por âncoras cobrindo Yin/Yang, Substâncias Vitais, **Relógio Orgânico 24h (destacando o meridiano ativo agora)**, 8 Princípios (Ba Gang), Língua & Pulso, **Mu Frontal / Shu Dorsal / Yuan (12 Zang-Fu)**, **10 Combinações Clássicas de Ouro**, 8 Vasos Maravilhosos, 8 Influentes e Segurança (códigos clicáveis direto para o mapa).

![Base MTC — Teoria Básica MTC](docs/img/base_mtc_teoria.png)

#### 18. Base de Conhecimento MTC — Auriculoterapia (`/prontuario/base-mtc/?aba=auriculoterapia`)
Mapa vetorial interativo da orelha com **34 pontos clicáveis**, **busca instantânea** por nome/zona/indicação, camada alternável de **zonas anatômicas** e **8 protocolos rápidos** com botões **👁 Destacar** e **📋 Copiar**.

![Base MTC — Auriculoterapia](docs/img/base_mtc_auriculo.png)

---

### 💬 Comunicação

#### 19. Mensagens / WhatsApp (`/comunicacao/`)
Fila unificada de mensagens enviadas (`wa.me` com templates configuráveis) e recebidas via **WhatsApp Cloud API oficial** (inbox com destaque para **urgentes**, filtros por status/direção/período, busca e vínculo automático ao paciente). Sem alertas fantasma de contexto.

![Mensagens](docs/img/mensagens.png)

---

### 💰 Financeiro e BI

#### 20. Financeiro — Resumo (`/financeiro/`)
Dashboard mensal com entradas/saídas, saldo, taxas e impostos provisionados, sessões pendentes de baixa financeira e **simulador de taxas** comparando Mercado Pago, Stripe e PagSeguro.

![Financeiro resumo](docs/img/financeiro.png)

#### 21. Financeiro — Transações (`/financeiro/transacoes/`)
Extrato completo de entradas e saídas com filtros responsivos por tipo, status e mês, conta contábil associada, taxas, impostos e acesso rápido a edição/exclusão.

![Financeiro transações](docs/img/financeiro_transacoes.png)

#### 22. Financeiro — Custos fixos (`/financeiro/custos-fixos/`)
Gestão dos custos do consultório por categoria e tipo (**mensal** rateado por sessão, **por domicílio** ou **pontual**), com **lançamento mensal idempotente no financeiro** (`lancar_mes`).

![Financeiro custos fixos](docs/img/financeiro_custos_fixos.png)

#### 23. Financeiro — Insumos (`/financeiro/insumos/`)
Visão financeira dos materiais do estoque (custo unitário e por sessão) com botão **Registrar compra**, que dá entrada no estoque e lança a saída no financeiro em uma única ação.

![Financeiro insumos](docs/img/financeiro_insumos.png)

#### 24. Financeiro — Planos (`/financeiro/planos/`)
Cadastro de modelos comerciais de pacote (particulares ou convênios/reembolso) usados para pré-preencher a criação de pacotes na ficha do paciente.

![Financeiro planos](docs/img/financeiro_planos.png)

#### 25. Financeiro — Indicadores / BI (`/financeiro/indicadores/`)
Painel gerencial com filtro de período (`30d`, `90d`, `180d`, `365d`): receita líquida pós taxas/impostos, margem operacional, **break-even (ponto de equilíbrio) e meta mensal configurável**, **taxa de faltas (no-show)**, faltas por dia da semana, **receita e margem por categoria**, retenção, ticket médio e **LTV médio por paciente**.

![Financeiro BI](docs/img/financeiro_bi.png)

---

### 🧾 Fiscal e contábil

#### 26. Fiscal — Documentos (`/fiscal/`)
Gestão de **Recibos em PDF** (com QR Code PIX BR Code) e **NFS-e** (rascunho, registro de emissão oficial, cancelamento em 2 etapas, botão **DPS** para simulação local do adaptador e-CNPJ A1), menu compacto `⋮` de ações por documento, emissão a partir de pagamentos elegíveis, emissão avulsa, envio por e-mail via SMTP local e **paginação**.

![Fiscal documentos](docs/img/fiscal.png)

#### 27. Fiscal — Resumo contábil (`/fiscal/contabil/`)
Relatórios mensais alinhados ao plano de contas do escritório: **Fluxo de caixa do banco**, **Balancete por conta** e **Livro caixa** com saldo corrido e recategorização inline de conta contábil, além de **⬇ CSV Livro**, **⬇ CSV Balancete** (UTF-8 BOM + `;`), **📦 Pacote Contador `.zip`** (download e envio por e-mail) e **🖨️ Imprimir**.

![Resumo contábil](docs/img/fiscal_contabil.png)

#### 28. Fiscal — Configuração (`/fiscal/config/`)
Dados do prestador (regime, CNPJ/CPF, inscrição municipal, endereço), chave/dados do **PIX** (QR Code no recibo), código de serviço LC 116, alíquota de ISS e configuração **SMTP** (permitindo limpar campos opcionais preservando a senha quando em branco).

![Configuração fiscal](docs/img/fiscal_config.png)

---

### 📦 Estoque e custos

#### 29. Estoque (`/estoque/`)
Controle de materiais de consumo agrupados por categoria, estoque atual, uso por sessão, equivalência **"qtd. de estoque por uso"**, previsão automática de **dias até zerar** e **último dia para pedir** considerando prazo do fornecedor.

![Estoque](docs/img/estoque.png)

#### 30. Painel de custos (`/estoque/custos/`)
Consolidação transparente do custo estimado por sessão: **insumos + rateio de custos fixos mensais (+ deslocamento para domicílio)**, média real de sessões/mês e referência de imposto provisionado.

![Painel de custos](docs/img/custos.png)

---

### ⚙️ Ajustes, segurança e ajuda

#### 31. Ajustes — Provedor de IA (`/ajustes/`)
Aba principal de configuração sem deploy: múltiplos provedores LLM (**Claude, Groq, OpenRouter, OpenAI, NVIDIA NIM, Ollama**), múltiplas chaves por provedor com failover automático, listagem de modelos, teste integrado, bloco legado recolhido em `<details>` e acesso às **8 abas** (IA, Transcrição, WhatsApp, Pagamentos, Preferências, Consumo/logs, Backup e **Sistema**).

![Ajustes IA](docs/img/ajustes.png)

#### 32. Ajustes — Pagamentos (`/ajustes/?aba=pagamentos`)
Taxas por gateway/meio usadas no simulador do Financeiro, escolha do gateway de cobrança online (Asaas, Mercado Pago, Stripe), chaves de API e **segredos dos webhooks** (`ASAAS_WEBHOOK_TOKEN`, `MP_WEBHOOK_SECRET`, `STRIPE_WEBHOOK_SECRET`).

![Ajustes Pagamentos](docs/img/ajustes_pagamentos.png)

#### 33. Ajustes — Backup (`/ajustes/?aba=backup`)
Backup manual e automático (**Completo** ou **Simples**), estimativa dinâmica de tamanho, criptografia **AES-256** do `.zip`, retenção diária + 1 mensal, envio por e-mail/FTP/FTPS com teste, histórico **paginado (20/pág.)**, totais no servidor, restauração com confirmação e exclusão individual.

![Ajustes Backup](docs/img/ajustes_backup.png)

#### 34. Ajustes — Saúde do Sistema (`/ajustes/?aba=sistema`)
Painel operacional interno: uso de disco do **PostgreSQL**, **mídia (sem Whisper)** e **backups**, status da fila do **worker (`django-q2`)** (última execução OK e falhas recentes), teste rápido de envio **SMTP** e interruptor para habilitar/desabilitar o **link externo de pré-anamnese** (desligado por padrão para uso 100% interno).

![Ajustes Sistema](docs/img/ajustes_sistema.png)

#### 35. Segurança e 2FA (`/seguranca/`)
Ativação de autenticação em dois fatores (**TOTP RFC 6238** offline via QR Code SVG para Google Authenticator, Authy, Bitwarden, 1Password etc.), geração de **8 códigos de recuperação** (hash SHA-256) e proteção contra força bruta integrada ao login.

![Segurança e 2FA](docs/img/seguranca_2fa.png)

#### 36. Ajuda in-app (`/ajuda/`)
Manual de uso completo dentro do próprio sistema (navegação por seções e suporte a Dark Mode), cobrindo cada tela, Mapa Anatômico SVG sincronizado, Insumos compactos + Salvar tudo, **66 Protocolos MTC em 3 abas separadas (com explicação de todas as categorias)**, **Base de Conhecimento MTC (5 abas + Auriculoterapia)**, fluxo financeiro, WhatsApp Cloud API, backup, segurança, LGPD e novidades da `v1.4.0`.

![Ajuda](docs/img/ajuda.png)

---

<div align="center">

**AcuOS v1.4.0** — Todos os direitos reservados · Uso interno do consultório

</div>
