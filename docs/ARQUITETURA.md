# Arquitetura — AcuOS

Monolito Django 5 + PostgreSQL 16, deploy em VPS própria via Docker Compose
(`web` gunicorn, `worker` django-q2, `db` Postgres). Acesso exclusivo do profissional
via **HTTPS + Access List no Nginx Proxy Manager** ou **VPN WireGuard**.

## Apps

| App | Responsabilidade |
|---|---|
| `pacientes` | Cadastro, ficha, pacotes, transações do paciente, `AnexoClinico` cifrado, exportação LGPD (art. 18), telefone compartilhável (`telefone_idx` não-único) |
| `agenda` | Agendamentos (exclusion constraint anti-overlap), séries recorrentes (`serie_id`, cancelamento em lote), `ListaEspera`, `SessionPackage`, custos extras |
| `prontuario` | `SessionNote` (`payload.mtc`), `AtendimentoAberto` (`pontos_rascunho`, `rascunho` cifrados), `TreatmentPlan`, `Anamnesis`, `Protocolo` + `protocolos_mtc.py` (66 clássicos: 56 sistêmicos em 9 categorias + 10 auriculares), `pontos_mtc.py` (atlas 159 pontos), `base_mtc_data.py` (`/base-mtc/`, 5 abas, 127 fichas completas, Mu/Shu/Yuan, 10 Combinações, 8 prot. aur.), `AIRun` (`output` cifrado), `contraindicacoes.py`, `orientacoes_pdf.py`, `documentos_pdf.py`, `_gravador_audio.html` (3 opções + `acuos_audio.js`), `pre_anamnese.py` (desligada por padrão), mapa SVG (`_mapa_pontos.html` + `acuos_mapa_pontos.js`) |
| `ia` | Providers intercambiáveis (Claude/Groq/OpenRouter/OpenAI/NVIDIA/Ollama), Whisper p/ transcrição, `AIRun` (sem texto clínico em claro) |
| `financeiro` | `Transaction`, `Plano`, `cobrancas.py` (links Asaas/MP/Stripe), `webhooks.py` (baixa automática), `pagamentos.py`, BI (`/indicadores/`) |
| `fiscal` | Recibos PDF, NFS-e, `nfse_api.py` (adaptador DPS/A1), `DocumentoFiscal`, **contábil**: livro caixa / balancete / fluxo de caixa + exportação CSV & impressão |
| `estoque` | `Material` (`mostrar_atendimento`, `qtd_por_uso`, `uso_por_sessao`), `Movimentacao`, `CustoFixo` |
| `comunicacao` | `Message` (fila WhatsApp), `whatsapp_api.py` (Cloud API + bot), msgs templates |
| `core` | `Setting`, `BackupRun`, backup zip AES-256, `auth_security.py` (2FA TOTP + rate limit), context processors com cache 45s, `static/vendor/` local |

## Fluxos-chave

### Atendimento → financeiro → estoque → contábil
1. Profissional abre **Iniciar atendimento** → `AtendimentoAberto`; o mapa anatômico SVG já carrega os pontos exatos do Plano IA vigente
2. **Salvar pontos / Confirmar pontos aplicados** → `POST /prontuario/paciente/<id>/atender/pontos/` persiste em `AtendimentoAberto.pontos_rascunho` (criptografado) sem fechar a tela
3. **💾 Salvar tudo (sem encerrar)** → `POST /prontuario/paciente/<id>/atender/rascunho/` persiste todos os campos, mapa e insumos em `AtendimentoAberto.rascunho` (criptografado) **sem encerrar e sem baixar estoque**
4. Ao **Encerrar / Finalizar**: `SessionNote` criada (`cobranca_pendente=True`), insumos viram `Movimentacao` de saída (`usos × qtd_por_uso`), IA enfileira ajuste pós-sessão
5. **💰 Finalizar** abre modal: avulsa (cria `Transaction` entrada), pacote (baixa `SessionPackage.sessoes_usadas` com trava anti-dupla), convênio (categoria própria), cortesia ou pendente
6. Pendências liquidáveis depois: ficha do paciente (`patient_cobranca`) ou Financeiro → Resumo
7. `Transaction.conta` classifica no plano de contas → aparece no livro caixa/balancete do Fiscal

### Pacotes
`Plano` (modelo comercial) → `SessionPackage` na ficha (compra gera `Transaction` prevista) → baixa manual no modal de finalização ou vínculo `Appointment.pacote` → status `esgotado` ao zerar.

### WhatsApp
`wa.me` manual (templates/régua/lembretes) + Cloud API oficial (webhook assinado → `Message`, bot menu interativo, badges no sidebar).

### Criptografia
`EncryptedFieldMixin` (Fernet, `core/crypto.py`) em campos sensíveis + `EncryptedJSONField` para payloads; índice cego `telefone_idx` / `remetente_idx` (HMAC-SHA256) p/ busca sem expor o número.

## Convenções

- Versionamento `vX.Y.Z` em README + login; commits em pt-BR com tag de versão
- Migrations: arquivo manual em `app/migrations/NNNN_nome.py` + `migrate` no container
- Deploy: `docker compose build && docker compose up -d`
- Ajuda do usuário: `templates/core/ajuda.html` (atualizar a cada feature)
