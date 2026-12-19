# AcupunctureOS — Documentação LGPD e Segurança

Documento de conformidade do **AcupunctureOS** (código interno: `lanhoso`) com a
Lei Geral de Proteção de Dados (Lei nº 13.709/2018) e registro das medidas de
segurança adotadas.

> **Escopo:** sistema de gestão de consultório individual de acupuntura.
> Operado por **um único profissional** (controlador dos dados), hospedado em
> VPS própria com acesso restrito via **WireGuard VPN**. Não é um SaaS.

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
| Logs de execuções de IA (sem conteúdo clínico) | `ia.AIRun` | Dado pessoal (técnico) |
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
OpenRouter, OpenAI, Ollama), `ia/services.py` aplica **pseudonimização**:
identificadores do paciente são substituídos por códigos neutros no payload.
Áudio bruto só é enviado ao serviço de transcrição; o texto resultante segue o
mesmo pipeline.

**Atenção — transferência internacional:** Anthropic, OpenAI, Groq e OpenRouter
processam dados fora do Brasil. Embora o conteúdo enviado seja pseudonimizado,
recomenda-se:

- Manter apenas o necessário no prompt (contexto já é resumido);
- Preferir **Ollama local** (`LLM_PROVIDER=ollama`) para máxima soberania dos dados;
- Registrar a escolha do titular caso ele se oponha à transferência
  (art. 33 — o controlador pode avaliar ressalvas contratuais dos provedores).

## 5. Direitos do titular (art. 18)

O paciente pode solicitar ao controlador:

- Confirmação de tratamento e acesso aos dados (prontuário completo);
- Correção de dados incompletos/errados;
- Anonimização, bloqueio ou eliminação de dados desnecessários;
- Portabilidade (exportação — pode ser atendida via admin/shell);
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

- **Rede:** aplicação exposta **somente via WireGuard VPN** — sem porta pública
  na internet para o painel.
- **Autenticação:** login Django obrigatório em **todas** as views
  (`@login_required`); usuário único do proprietário com senha forte.
- **Autorização:** single-tenant — não há papéis adicionais; qualquer usuário
  autenticado tem acesso total (coerente com uso por um único profissional).
- **Sessões:** cookies de sessão padrão do Django; expiração por `SESSION_COOKIE_AGE`.
- **Admin Django** (`/admin/`): protegido pelo mesmo login + permissão `is_staff`.

### 7.2 Proteção de dados em repouso e trânsito

- Banco PostgreSQL em container isolado na rede interna do compose (sem porta
  exposta); comunicação app↔banco dentro da rede Docker.
- Tráfego do profissional → VPS criptografado pelo túnel WireGuard.
- `SECRET_KEY`, senhas de banco e chaves de API apenas em `.env` (fora do git).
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
