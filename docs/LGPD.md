# AcuOS — Documentação LGPD e Segurança

Documento de conformidade do **AcuOS** (código interno: `acuos`) com a
Lei Geral de Proteção de Dados (Lei nº 13.709/2018) e registro das medidas de
segurança adotadas.

> **Escopo:** sistema de gestão de consultório individual de acupuntura.
> Operado por **um único profissional** (controlador dos dados), hospedado em
> VPS própria com acesso restrito via **Nginx Proxy Manager (HTTPS Force SSL + Access List)**
> ou **WireGuard VPN**. Não é um SaaS.

---

## 1. Controlador e operador

| Papel | Quem |
|---|---|
| **Controlador** | O profissional de acupuntura titular do consultório (usuário do sistema) |
| **Operador do sistema** | Infraestrutura VPS própria; o software é operado pelo próprio controlador |

Como o controlador e o operador são a mesma pessoa/equipe, não há contrato de
operação (art. 39) com terceiros — as obrigações de controlador aplicam-se
diretamente.

## 2. Dados tratados (inventário)

| Dado | Onde | Categoria LGPD |
|---|---|---|
| Nome, telefone, e-mail, endereço, data de nascimento | `pacientes.Patient` | Identificação |
| CPF (se preenchido) | `pacientes.Patient` | Identificação |
| Dados de saúde: queixa, anamnese, sinais MTC, evolução SOAP, pontos, diagnóstico, plano de tratamento | `prontuario.*` | **Dado sensível (art. 5º, II)** |
| Consentimento LGPD do paciente | `pacientes.Consent` | Dado pessoal |
| Agendamentos, pacotes de sessões | `agenda.*` | Dado pessoal |
| Transações financeiras vinculadas a paciente | `financeiro.Transaction` | Dado pessoal |
| Transcrições e resumos de áudio de anamnese | `prontuario.Anamnesis.transcricao`, `media/` | **Dado sensível** |
| Logs de execuções de IA (`input_resumo` apenas metadados técnicos; `output` cifrado com `EncryptedJSONField` / Fernet) | `ia.AIRun` | Dado pessoal / sensível (cifrado) |
| Anexos clínicos (exames, fotos da língua/pulso — arquivo cifrado em disco com Fernet) | `pacientes.AnexoClinico` | **Dado sensível (cifrado)** |
| Mensagens de WhatsApp (entrada/saída, `wa.me` e Cloud API oficial Meta) | `comunicacao.Message` | Dado pessoal / possível dado sensível |
| Documentos fiscais (recibo PDF, payload NFS-e, e-mail de envio) | `fiscal.DocumentoFiscal` | Dado pessoal / fiscal |
| Credenciais de acesso do profissional | Django auth | Dado pessoal (credencial) |

**Não são coletados:** dados de navegação de pacientes (não há site/portal),
cartões de pagamento, nem dados de terceiros além do paciente.

## 3. Finalidade e base legal

| Finalidade | Base legal |
|---|---|
| Prestação de cuidado em saúde (prontuário, anamnese, plano de tratamento) | Art. 11, II, "f" — tutela da saúde, em procedimento realizado por profissionais de saúde |
| Gestão da agenda e dos pacotes de sessões | Art. 7º, V — execução de contrato/prestação de serviço |
| Controle financeiro do consultório | Art. 7º, V — execução de contrato |
| Registro de consentimento do paciente | Art. 7º, I — consentimento |
| Uso de IA como copiloto clínico | Art. 11, II, "f" — tutela da saúde; **sempre com revisão/aprovação humana** |

O uso de IA **não** substitui decisão clínica: planos gerados pela IA exigem
assinatura do profissional (`TreatmentPlan.assinado_por`), e todo envio a
provedores de IA é registrado em `AIRun` para auditoria.

## 4. Pseudonimização antes de envio à IA

Antes de qualquer dado clínico sair para provedores de IA (Anthropic, Groq,
OpenRouter, OpenAI, NVIDIA NIM, Ollama), `ia/services.py` aplica **pseudonimização**:
identificadores diretos do paciente são substituídos por códigos neutros (`P#<id>`) no payload.
Áudio bruto só é enviado ao serviço de transcrição; o texto resultante segue o
mesmo pipeline.

**Atenção — transferência internacional e terceiros:**
- **Provedores de IA:** Anthropic, OpenAI, Groq, OpenRouter e NVIDIA NIM processam dados fora do Brasil. Prefira **Ollama local** (`LLM_PROVIDER=ollama`) e **Whisper local** para máxima soberania dos dados.
- **WhatsApp Cloud API (Meta):** quando ativada, mensagens trafegam pela infraestrutura internacional da Meta (webhook validado por `X-Hub-Signature-256`).
- **Gateways de pagamento (Asaas, Mercado Pago, Stripe):** ao gerar link de pagamento online via API, nome, e-mail, CPF/CNPJ (Asaas) e valor/descrição da consulta são enviados ao gateway escolhido.

## 5. Direitos do titular (art. 18)

O paciente pode solicitar ao controlador:

- Confirmação de tratamento e acesso aos dados (prontuário completo);
- Correção de dados incompletos/errados;
- Anonimização, bloqueio ou eliminação de dados desnecessários;
- **Portabilidade / acesso (art. 18):** disponível diretamente na ficha do paciente pelo botão **⬇ LGPD** (exportação JSON completa dos dados do titular).
- **Pré-anamnese:** link temporário assinado (expira em 24h) que coleta consentimento `lgpd_saude` com timestamp, IP e user agent antes de criar o rascunho.
- **Autenticação reforçada:** suporte opcional a **2FA (TOTP)** com 8 códigos de recuperação e rate limit de login (5 falhas em 15 min → HTTP 429).
- Informação sobre compartilhamentos (provedores de IA utilizados);
- Revogação do consentimento — registrado em `pacientes.Consent`.

**Procedimento:** solicitação verbal ou escrita ao profissional; resposta em até
15 dias. Dados de prontuário devem ser mantidos pelo prazo legal mesmo após
revogação de consentimento, salvo determinação legal em contrário.

## 6. Retenção

| Dado | Prazo |
|---|---|
| Prontuário e dados de saúde | Mínimo de **20 anos** a partir da última entrada (Res. CFM 1.821/2007 e LC 137/2010 para registros de saúde; recomenda-se política conservadora) |
| Dados cadastrais sem relação clínica | Até solicitação de exclusão do titular |
| Logs de IA (`AIRun`) | Enquanto úteis para auditoria; sem conteúdo clínico |
| Backups | Ciclo de retenção definido na rotina de backup (sugestão: 30–90 dias) |

## 7. Medidas de segurança

### 7.1 Controle de acesso

- **Rede:** aplicação exposta **via WireGuard VPN** ou **HTTPS exclusivo atrás do Nginx Proxy Manager (NPM) com Access List (senha extra antes do login + 2FA)** — nunca exposta publicamente sem autenticação em duas camadas; `robots.txt` (`Disallow: /`) e `<meta name="robots" content="noindex, nofollow">` ativos.
- **Autenticação:** login Django obrigatório em **todas** as views
  (`@login_required`); usuário único do proprietário com senha forte.
- **Autorização:** single-tenant — não há papéis adicionais; qualquer usuário
  autenticado tem acesso total (coerente com uso por um único profissional).
- **Sessões:** cookies de sessão padrão do Django; expiração por `SESSION_COOKIE_AGE`.
- **Admin Django** (`/admin/`): **removido do menu do sistema**; rota mantida apenas para manutenção técnica eventual de superusuário (`is_staff`), protegida pelo mesmo login e 2FA (quando ativo).

### 7.2 Proteção de dados em repouso e trânsito

- **Criptografia em repouso (`core/crypto.py`):** campos sensíveis de `pacientes`, `prontuario`, `agenda`, `comunicacao`, `financeiro` e `fiscal` são cifrados com **Fernet (AES-128-CBC + HMAC-SHA256)**. Buscas exatas de telefone usam índice cego determinístico (`telefone_idx` / `remetente_idx` via HMAC-SHA256).
- **Chave mestra:** recomenda-se definir `ACUOS_DADOS_KEY` no `.env` (gerada via `python manage.py gerar_chaves`), mantendo-a fora do banco de dados. Sem ela, o sistema utiliza chave automática armazenada em `core.Setting` (`DADOS_CHAVE`).
- **Backups criptografados:** quando `BACKUP_SENHA` está definida (`.env` ou Ajustes), os arquivos `.zip` gerados recebem criptografia **AES-256** (`pyzipper`).
- **Rede:** banco PostgreSQL em container isolado na rede interna do compose (sem porta exposta). Tráfego do profissional → VPS criptografado pelo túnel WireGuard ou por **HTTPS (TLS/Let's Encrypt via Nginx Proxy Manager com Force SSL, Access List e `HTTPS_ONLY=1`)**. Se houver túnel HTTPS para webhook do WhatsApp, expor **exclusivamente** `/comunicacao/webhook/` sem Basic Auth.
- `SECRET_KEY`, senhas de banco e chaves de API apenas em `.env` (fora do git) ou marcadas como `sensivel=True` em `core.Setting`.
- `.env` e `media/` excluídos do repositório via `.gitignore`.

### 7.3 Boas práticas operacionais

- **Backups:** `pg_dump` diário criptografado com envio offsite (ver README § Backup).
- **Logs:** `AIRun` registra provedor/modelo/tokens/erros sem conteúdo clínico.
- **Sem telemetria:** o sistema não envia analytics nem dados de uso para terceiros.
- **Atualizações:** imagens Docker reconstruídas a partir do código-fonte;
  dependências fixadas em `requirements.txt`.

### 7.4 Medidas organizacionais

- Dispositivo do profissional com bloqueio de tela e VPN sempre ativa;
- Senha do banco e `SECRET_KEY` geradas aleatoriamente e não compartilhadas;
- Revogação de acesso = troca de senha do usuário Django.

## 8. Incidentes de segurança

Em caso de incidente envolvendo dados pessoais (art. 48 LGPD):

1. Conter (revogar sessões, trocar credenciais, isolar container);
2. Avaliar dados afetados e titulares;
3. Notificar a **ANPD** e os titulares em prazo razoável, quando houver risco ou dano relevante;
4. Registrar o incidente e as ações tomadas.

## 9. Dados de pacientes de teste

O banco atual contém **dados fictícios** (nomes como "Maria Silva", "Ana Costa").
Antes de uso real, recomenda-se limpar ou exportar e reiniciar a base.

## 10. Histórico do documento

| Versão | Data | Alteração |
|---|---|---|
| 1.0 | 2025-12 | Criação — inventário, bases legais, pseudonimização, retenção, segurança |
| 1.1 | 2026-12 | Atualização — criptografia Fernet (`ACUOS_DADOS_KEY`), índice cego, backup AES-256 (`BACKUP_SENHA`), Meta WhatsApp Cloud API, gateways (Asaas/MP/Stripe), NVIDIA NIM, regra de exposição restrita do webhook e redução de exposição em `AIRun.input_resumo` |
| 1.2 | 2026-12 | v1.31.0 — `AIRun.output` e `AnexoClinico` criptografados com Fernet, exportação LGPD (art. 18) em JSON na ficha, pré-anamnese com link assinado de 24h, 2FA (TOTP) + rate limit no login, assets locais sem CDN |
| 1.3 | 2026-12 | v1.32.0 — pré-anamnese externa desativada por padrão (`PRE_ANAMNESE_ATIVA=0`, uso 100% interno), controle em `Ajustes → Sistema`; prontuário completo PDF autenticado |
