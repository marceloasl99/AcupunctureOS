# Arquitetura — AcupunctureOS

Monolito Django 5 + PostgreSQL 16, deploy em VPS própria via Docker Compose
(`web` gunicorn, `worker` django-q2, `db` Postgres). Acesso só via VPN WireGuard.

## Apps

| App | Responsabilidade |
|---|---|
| `pacientes` | Cadastro, ficha, pacotes, transações do paciente, anamnese |
| `agenda` | Agendamentos (exclusion constraint anti-overlap), séries recorrentes, `SessionPackage`, custos extras |
| `prontuario` | `SessionNote` (payload criptografado), `TreatmentPlan`, `Anamnesis`, sessão de atendimento aberta, `cobranca_pendente` |
| `ia` | Providers intercambiáveis (Claude/Groq/OpenRouter/OpenAI/NVIDIA/Ollama), Whisper p/ transcrição, `AIRun` |
| `financeiro` | `Transaction` (+ `conta` contábil, `PLANO_CONTAS`), `Plano` (modelos de pacote), `cobrancas.py` (links Asaas/MP/Stripe + `lancar_cobranca_sessao`), `pagamentos.py` (taxas/simulador) |
| `fiscal` | Recibos PDF, NFS-e, `DocumentoFiscal`, **contábil**: livro caixa / balancete / fluxo de caixa |
| `estoque` | `Material` (`mostrar_atendimento`, `qtd_por_uso`, `uso_por_sessao`), `Movimentacao`, `CustoFixo` |
| `comunicacao` | `Message` (fila WhatsApp), `whatsapp_api.py` (Cloud API + bot), msgs templates |
| `core` | `Setting` (chave/valor sensível), `BackupRun`, backup zip AES-256, context processors (sidebar), processamento_status |

## Fluxos-chave

### Atendimento → financeiro → estoque → contábil
1. Profissional abre **Iniciar atendimento** → `AtendimentoAberto` + rascunho em localStorage
2. Ao **Salvar**: `SessionNote` criada (`cobranca_pendente=True`), insumos viram `Movimentacao` de saída (`usos × qtd_por_uso`), IA enfileira ajuste pós-sessão
3. **💰 Finalizar** abre modal: avulsa (cria `Transaction` entrada), pacote (baixa `SessionPackage.sessoes_usadas` com trava anti-dupla), convênio (categoria própria), cortesia ou pendente
4. Pendências liquidáveis depois: ficha do paciente (`patient_cobranca`) ou Financeiro → Resumo
5. `Transaction.conta` classifica no plano de contas → aparece no livro caixa/balancete do Fiscal

### Pacotes
`Plano` (modelo comercial) → `SessionPackage` na ficha (compra gera `Transaction` prevista) → baixa manual no modal de finalização ou vínculo `Appointment.pacote` → status `esgotado` ao zerar.

### WhatsApp
`wa.me` manual (templates/régua/lembretes) + Cloud API oficial (webhook assinado → `Message`, bot menu interativo, badges no sidebar).

### Criptografia
`EncryptedFieldMixin` (Fernet, `core/crypto.py`) em campos sensíveis + `EncryptedJSONField` para payloads; índice cego `*_hash` p/ busca de telefone sem expor.

## Convenções

- Versionamento `vX.Y.Z` em README + login; commits em pt-BR com tag de versão
- Migrations: arquivo manual em `app/migrations/NNNN_nome.py` + `migrate` no container
- Deploy: `docker compose build && docker compose up -d`
- Ajuda do usuário: `templates/core/ajuda.html` (atualizar a cada feature)
