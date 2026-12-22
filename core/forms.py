from django import forms

from .models import Setting

# (chave, label, sensível, grupo)
KNOWN_SETTINGS = [
    # --- Provedor de IA (LLM) ---
    ("LLM_PROVIDER", "Provedor de IA ativo", False, "ia_provedor"),
    ("ANTHROPIC_API_KEY", "Chave Anthropic (Claude)", True, "ia_provedor"),
    ("CLAUDE_MODEL", "Modelo Claude", False, "ia_provedor"),
    ("GROQ_API_KEY", "Chave Groq (LLM + Whisper)", True, "ia_provedor"),
    ("GROQ_LLM_MODEL", "Modelo Groq (LLM)", False, "ia_provedor"),
    ("OPENROUTER_API_KEY", "Chave OpenRouter", True, "ia_provedor"),
    ("OPENROUTER_MODEL", "Modelo OpenRouter", False, "ia_provedor"),
    ("OPENAI_API_KEY", "Chave OpenAI", True, "ia_provedor"),
    ("OPENAI_MODEL", "Modelo OpenAI", False, "ia_provedor"),
    ("NVIDIA_API_KEY", "Chave NVIDIA NIM (build.nvidia.com)", True, "ia_provedor"),
    ("NVIDIA_MODEL", "Modelo NVIDIA NIM", False, "ia_provedor"),
    ("OPENROUTER_ONLY_FREE", "OpenRouter: listar só modelos gratuitos (1=sim)", False, "ia_provedor"),
    ("OLLAMA_BASE_URL", "URL do Ollama (ex: http://localhost:11434/v1)", False, "ia_provedor"),
    ("OLLAMA_MODEL", "Modelo Ollama", False, "ia_provedor"),
    # --- Transcrição de áudio ---
    ("TRANSCRICAO_PROVIDER", "Serviço de transcrição", False, "transcricao"),
    ("GROQ_WHISPER_MODEL", "Modelo Whisper Groq", False, "transcricao"),
    ("WHISPER_LOCAL_MODEL", "Modelo Whisper local", False, "transcricao"),
    ("AUDIO_APAGAR_APOS_PROCESSAR", "Apagar áudio bruto após transcrever", False, "transcricao"),
    ("AUDIO_RETENCAO_DIAS", "Conservar áudio bruto por", False, "transcricao"),
    # --- WhatsApp do escritório ---
    ("WHATSAPP_NUMERO", "Número do WhatsApp do escritório", False, "whatsapp"),
    ("WHATSAPP_NOME", "Nome de exibição no WhatsApp", False, "whatsapp"),
    ("MSG_ASSINATURA", "Assinatura das mensagens", False, "whatsapp"),
    ("MSG_CONFIRMACAO", "Modelo: confirmação de agendamento", False, "whatsapp"),
    ("MSG_LEMBRETE", "Modelo: lembrete de consulta", False, "whatsapp"),
    ("MSG_RETORNO", "Modelo: convite de retorno", False, "whatsapp"),
    ("MSG_PAGAMENTO", "Modelo: cobrança/pagamento", False, "whatsapp"),
    ("LEMBRETE_ANTECEDENCIA_H", "Lembrete: enviar X horas antes", False, "whatsapp"),
    # --- WhatsApp Cloud API (oficial Meta — ver Ajuda > WhatsApp API) ---
    ("WHATSAPP_API_ATIVO", "API oficial: integração ativa", False, "whatsapp"),
    ("WHATSAPP_PHONE_NUMBER_ID", "Phone Number ID (Meta)", False, "whatsapp"),
    ("WHATSAPP_WABA_ID", "WABA ID (Meta)", False, "whatsapp"),
    ("WHATSAPP_ACCESS_TOKEN", "Access Token permanente", True, "whatsapp"),
    ("WHATSAPP_APP_SECRET", "App Secret (assinatura do webhook)", True, "whatsapp"),
    ("WHATSAPP_VERIFY_TOKEN", "Verify Token do webhook (string sua)", False, "whatsapp"),
    ("WHATSAPP_AUTO_REPLY", "Resposta automática p/ msgs recebidas (vazio = só registra)", False, "whatsapp"),
    ("WHATSAPP_BOT_MENU", "Menu interativo do bot (1=sim, 0=não)", False, "whatsapp"),
    ("WHATSAPP_PRECOS", "Bot: tabela de preços (opção 3 do menu)", False, "whatsapp"),
    ("WHATSAPP_LOCAIS", "Bot: locais/horários de atendimento (opção 4)", False, "whatsapp"),
    # --- Gateways de pagamento ---
    ("PAGAMENTO_MP_CREDITO", "Mercado Pago — crédito %;fixo (ex: 4.98;0)", False, "pagamentos"),
    ("PAGAMENTO_MP_DEBITO", "Mercado Pago — débito %;fixo (ex: 1.99;0)", False, "pagamentos"),
    ("PAGAMENTO_MP_PIX", "Mercado Pago — Pix % (ex: 0.99)", False, "pagamentos"),
    ("PAGAMENTO_STRIPE_CREDITO", "Stripe — crédito %;fixo (ex: 3.99;0.39)", False, "pagamentos"),
    ("PAGAMENTO_STRIPE_DEBITO", "Stripe — débito %;fixo", False, "pagamentos"),
    ("PAGAMENTO_STRIPE_PIX", "Stripe — Pix % (ex: 1.19)", False, "pagamentos"),
    ("PAGAMENTO_PAGSEGURO_CREDITO", "PagSeguro — crédito %;fixo", False, "pagamentos"),
    ("PAGAMENTO_PAGSEGURO_DEBITO", "PagSeguro — débito %;fixo", False, "pagamentos"),
    ("PAGAMENTO_PAGSEGURO_PIX", "PagSeguro — Pix %", False, "pagamentos"),
    # --- Cobrança online automática (link de pagamento via API) ---
    ("COBRANCA_GATEWAY", "Gateway de cobrança online", False, "pagamentos"),
    ("ASAAS_API_KEY", "Asaas — API Key ($aact_...)", True, "pagamentos"),
    ("ASAAS_SANDBOX", "Asaas — usar ambiente de testes/sandbox (1=sim)", False, "pagamentos"),
    ("MP_ACCESS_TOKEN", "Mercado Pago — Access Token", True, "pagamentos"),
    ("STRIPE_SECRET_KEY", "Stripe — Secret Key (sk_...)", True, "pagamentos"),
    ("ASAAS_WEBHOOK_TOKEN", "Asaas — Webhook Token (asaas-access-token)", True, "pagamentos"),
    ("MP_WEBHOOK_SECRET", "Mercado Pago — Webhook Token (x-webhook-token)", True, "pagamentos"),
    ("STRIPE_WEBHOOK_SECRET", "Stripe — Webhook Secret (whsec_...)", True, "pagamentos"),

    # --- Preferências ---
    ("NOME_CONSULTORIO", "Nome do consultório", False, "preferencias"),
    ("SITE_WHATSAPP_NUMBER", "WhatsApp do site (legado)", False, "preferencias"),
    ("SESSAO_DURACAO_MIN", "Duração padrão da sessão (min)", False, "preferencias"),
    ("INTERVALO_ENTRE_SESSOES_MIN", "Intervalo entre sessões (min)", False, "preferencias"),
    ("AGENDA_HORA_INI", "Agenda: hora inicial do grid", False, "preferencias"),
    ("AGENDA_HORA_FIM", "Agenda: hora final do grid", False, "preferencias"),
    ("AGENDA_MOSTRAR_FDS", "Agenda: mostrar sábado/domingo", False, "preferencias"),
    ("RETORNO_DIAS", "Reativação: dias sem sessão p/ sugerir retorno", False, "preferencias"),
    ("FINANCEIRO_IMPOSTO_PCT", "Imposto provisionado s/ entradas (%)", False, "preferencias"),
    # --- Backup ---
    ("BACKUP_ATIVO", "Backup automático ativo (1=sim, 0=não)", False, "backup"),
    ("BACKUP_FREQ", "Frequência do backup", False, "backup"),
    ("BACKUP_HORA", "Hora do backup (0-23)", False, "backup"),
    ("BACKUP_RETENCAO", "Manter backups diários por N dias (mais antigos: 1 por mês)", False, "backup"),
    ("BACKUP_INCLUIR_MEDIA", "Incluir arquivos de mídia/áudios (1=sim, 0=não)", False, "backup"),
    ("BACKUP_EMAIL", "Enviar backup por e-mail (1=sim, 0=não)", False, "backup"),
    ("BACKUP_EMAIL_PARA", "E-mail de destino do backup", False, "backup"),
    ("BACKUP_FTP_HOST", "FTP: servidor (ex: ftp.seuservidor.com)", False, "backup"),
    ("BACKUP_FTP_PORT", "FTP: porta (padrão 21)", False, "backup"),
    ("BACKUP_FTP_USER", "FTP: usuário", False, "backup"),
    ("BACKUP_FTP_PASS", "FTP: senha", True, "backup"),
    ("BACKUP_FTP_PATH", "FTP: diretório remoto (ex: /backups)", False, "backup"),
    ("BACKUP_FTP_TLS", "FTP: usar FTPS/TLS (1=sim, 0=não)", False, "backup"),
]

GRUPOS = [
    ("ia_provedor", "Provedor de IA (LLM)"),
    ("transcricao", "Transcrição de áudio"),
    ("whatsapp", "WhatsApp do escritório"),
    ("pagamentos", "Pagamentos"),
    ("preferencias", "Preferências"),
    ("backup", "Backup"),
]

CHOICES_LLM_PROVIDER = [
    ("claude", "Anthropic Claude"),
    ("groq", "Groq"),
    ("openrouter", "OpenRouter"),
    ("openai", "OpenAI"),
    ("nvidia", "NVIDIA NIM"),
    ("ollama", "Ollama (local)"),
]

CHOICES_TRANSCRICAO = [
    ("groq", "Groq Whisper (API)"),
    ("local", "Whisper local (faster-whisper — sem API, roda no servidor)"),
]

CHOICES_BACKUP_FREQ = [
    ("diario", "Diário"),
    ("semanal", "Semanal (domingo)"),
]

CHOICES_BACKUP_HORA = [(h, f"{h:02d}:17") for h in range(24)]

CHOICES_COBRANCA_GATEWAY = [
    ("asaas", "Asaas — menor taxa de crédito à vista, Pix tarifa fixa"),
    ("mercadopago", "Mercado Pago — aprovação imediata, dominante no BR"),
    ("stripe", "Stripe — melhor API, aceita cobrança internacional"),
]

CHOICES_GROQ_WHISPER = [
    ("whisper-large-v3", "whisper-large-v3 — melhor qualidade"),
    ("whisper-large-v3-turbo", "whisper-large-v3-turbo — rápido e preciso"),
    ("distil-whisper-large-v3", "distil-whisper-large-v3 — mais leve"),
]

CHOICES_WHISPER_LOCAL = [
    ("tiny", "tiny (~75 MB) — mais rápido, menos preciso"),
    ("base", "base (~145 MB) — equilíbrio (padrão)"),
    ("small", "small (~460 MB) — mais preciso, mais lento"),
    ("medium", "medium (~1.5 GB) — máximo, pesado p/ VPS pequena"),
]

CHOICES_SIM_NAO = [
    ("1", "Sim"),
    ("0", "Não"),
]

CHOICES_RETENCAO_DIAS = [
    ("0", "Para sempre"),
    ("1", "1 dia"),
    ("3", "3 dias"),
    ("7", "7 dias"),
    ("15", "15 dias"),
    ("30", "30 dias"),
    ("60", "60 dias"),
    ("90", "90 dias"),
    ("180", "180 dias"),
    ("365", "365 dias (1 ano)"),
]

CHOICES_LEMBRETE_H = [
    ("1", "1 hora antes"), ("2", "2 horas antes"), ("3", "3 horas antes"),
    ("4", "4 horas antes"), ("6", "6 horas antes"), ("12", "12 horas antes"),
    ("24", "24 horas (1 dia) antes"), ("48", "48 horas (2 dias) antes"),
]
CHOICES_SESSAO_MIN = [(str(m), f"{m} min") for m in (15, 20, 30, 40, 45, 50, 60)]
CHOICES_INTERVALO_MIN = [
    ("0", "Sem intervalo"), ("5", "5 min"), ("10", "10 min"),
    ("15", "15 min"), ("20", "20 min"), ("30", "30 min"),
]
CHOICES_HORA_INI = [(str(h), f"{h:02d}:00") for h in range(5, 13)]
CHOICES_HORA_FIM = [(str(h), f"{h:02d}:00") for h in range(17, 24)]
CHOICES_RETORNO_DIAS = [(str(d), f"{d} dias") for d in (15, 30, 45, 60, 90, 180)]
CHOICES_IMPOSTO_PCT = [(str(p), f"{p}%") for p in (0, 3, 4, 5, 6, 8, 10, 12, 15)]

# valor efetivo quando o Setting ainda não foi gravado (espelha o default do código)
DEFAULTS_POR_CAMPO = {
    "SESSAO_DURACAO_MIN": "50",
    "INTERVALO_ENTRE_SESSOES_MIN": "10",
    "AGENDA_HORA_INI": "7",
    "AGENDA_HORA_FIM": "22",
    "AGENDA_MOSTRAR_FDS": "0",
    "RETORNO_DIAS": "30",
    "FINANCEIRO_IMPOSTO_PCT": "0",
    "LEMBRETE_ANTECEDENCIA_H": "24",
    "WHATSAPP_BOT_MENU": "1",
    "COBRANCA_GATEWAY": "mercadopago",
}

CHOICES_POR_CAMPO = {
    "LLM_PROVIDER": CHOICES_LLM_PROVIDER,
    "TRANSCRICAO_PROVIDER": CHOICES_TRANSCRICAO,
    "GROQ_WHISPER_MODEL": CHOICES_GROQ_WHISPER,
    "WHISPER_LOCAL_MODEL": CHOICES_WHISPER_LOCAL,
    "AUDIO_APAGAR_APOS_PROCESSAR": CHOICES_SIM_NAO,
    "AUDIO_RETENCAO_DIAS": CHOICES_RETENCAO_DIAS,
    "BACKUP_FREQ": CHOICES_BACKUP_FREQ,
    "COBRANCA_GATEWAY": CHOICES_COBRANCA_GATEWAY,
    "ASAAS_SANDBOX": CHOICES_SIM_NAO,
    "WHATSAPP_API_ATIVO": CHOICES_SIM_NAO,
    "WHATSAPP_BOT_MENU": CHOICES_SIM_NAO,
    "LEMBRETE_ANTECEDENCIA_H": CHOICES_LEMBRETE_H,
    "SESSAO_DURACAO_MIN": CHOICES_SESSAO_MIN,
    "INTERVALO_ENTRE_SESSOES_MIN": CHOICES_INTERVALO_MIN,
    "AGENDA_HORA_INI": CHOICES_HORA_INI,
    "AGENDA_HORA_FIM": CHOICES_HORA_FIM,
    "AGENDA_MOSTRAR_FDS": CHOICES_SIM_NAO,
    "RETORNO_DIAS": CHOICES_RETORNO_DIAS,
    "FINANCEIRO_IMPOSTO_PCT": CHOICES_IMPOSTO_PCT,
}


class SettingsForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for chave, label, sensivel, grupo in KNOWN_SETTINGS:
            atual = Setting.get(chave, "")
            field_name = chave.lower()
            kwargs_field = {
                "label": label,
                "required": False,
                "initial": atual,
                "help_text": "••••••••" if sensivel and atual else "",
            }
            if chave in CHOICES_POR_CAMPO:
                choices = list(CHOICES_POR_CAMPO[chave])
                valores = {v for v, _ in choices}
                # valor atual fora da lista → inclui como opção extra
                if atual and atual not in valores:
                    choices.insert(0, (atual, f"{atual} (atual)"))
                inicial = atual or DEFAULTS_POR_CAMPO.get(chave, "") or next(iter(choices))[0]
                self.fields[field_name] = forms.ChoiceField(
                    label=label,
                    required=False,
                    choices=choices,
                    initial=inicial,
                    widget=forms.Select(attrs={"class": "form-select form-select-sm"}),
                )
            elif sensivel:
                self.fields[field_name] = forms.CharField(
                    widget=forms.PasswordInput(render_value=True, attrs={"class": "form-control form-control-sm"}),
                    **kwargs_field,
                )
            elif chave.startswith("MSG_") or chave in ("WHATSAPP_NOME", "WHATSAPP_AUTO_REPLY", "WHATSAPP_PRECOS", "WHATSAPP_LOCAIS"):
                self.fields[field_name] = forms.CharField(
                    widget=forms.Textarea(attrs={"rows": 2, "class": "form-control form-control-sm"}),
                    **kwargs_field,
                )
            else:
                self.fields[field_name] = forms.CharField(
                    widget=forms.TextInput(attrs={"class": "form-control form-control-sm"}),
                    **kwargs_field,
                )
            self.fields[field_name].grupo = grupo

    def save(self):
        for chave, label, sensivel, grupo in KNOWN_SETTINGS:
            # Só atualiza campos que vieram no POST (abas separadas)
            if chave.lower() not in self.data:
                continue
            valor = self.cleaned_data.get(chave.lower(), "")
            # Campos sensíveis vazios não sobrescrevem a chave existente
            if sensivel and not valor:
                continue
            Setting.set(chave, valor, descricao=label, sensivel=sensivel)


class BackupSettingsForm(forms.Form):
    """Form dedicado da aba Backup — checkboxes e campos condicionais."""

    ativo = forms.BooleanField(label="Ativar backup automático", required=False)
    freq = forms.ChoiceField(label="Frequência", choices=CHOICES_BACKUP_FREQ)
    hora = forms.ChoiceField(label="Horário", choices=CHOICES_BACKUP_HORA)
    retencao = forms.IntegerField(
        label="Manter backups diários por N dias", min_value=1, max_value=3650
    )
    tipo_backup = forms.ChoiceField(
        label="Tipo de backup",
        choices=[
            ("completo", "Completo — dados + arquivos de mídia (fotos, PDFs de recibos)"),
            ("simples", "Simples — só dados do banco (pacientes, agenda, planos, fiscal). Ideal p/ e-mail"),
        ],
        widget=forms.RadioSelect,
    )
    email = forms.BooleanField(label="Enviar por e-mail", required=False)
    email_para = forms.EmailField(label="E-mail de destino", required=False)
    ftp = forms.BooleanField(label="Enviar por FTP/FTPS", required=False)
    ftp_host = forms.CharField(label="Servidor", required=False)
    ftp_port = forms.IntegerField(label="Porta", required=False, min_value=1, max_value=65535)
    ftp_user = forms.CharField(label="Usuário", required=False)
    ftp_pass = forms.CharField(label="Senha", required=False, widget=forms.PasswordInput(render_value=False))
    ftp_path = forms.CharField(label="Diretório remoto", required=False)
    ftp_tls = forms.BooleanField(label="Usar FTPS (TLS)", required=False)
    senha_zip = forms.CharField(
        label="Senha do arquivo .zip (AES-256)", required=False,
        widget=forms.PasswordInput(render_value=False),
        help_text="Deixe em branco para manter a atual. Sem senha = zip aberto.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field, forms.BooleanField):
                field.widget.attrs["class"] = "form-check-input"
            elif isinstance(field, forms.ChoiceField):
                field.widget.attrs["class"] = "form-select form-select-sm"
            else:
                field.widget.attrs.setdefault("class", "form-control form-control-sm")

    @classmethod
    def initials(cls):
        return {
            "ativo": Setting.get("BACKUP_ATIVO", "0") == "1",
            "freq": Setting.get("BACKUP_FREQ", "diario") or "diario",
            "hora": str(int(Setting.get("BACKUP_HORA", "3") or 3)),
            "retencao": int(Setting.get("BACKUP_RETENCAO", "30") or 30),
            "tipo_backup": "completo" if Setting.get("BACKUP_INCLUIR_MEDIA", "1") == "1" else "simples",
            "email": Setting.get("BACKUP_EMAIL", "0") == "1",
            "email_para": Setting.get("BACKUP_EMAIL_PARA", ""),
            "ftp": Setting.get("BACKUP_FTP", "0") == "1",
            "ftp_host": Setting.get("BACKUP_FTP_HOST", ""),
            "ftp_port": int(Setting.get("BACKUP_FTP_PORT", "21") or 21),
            "ftp_user": Setting.get("BACKUP_FTP_USER", ""),
            "ftp_pass": "",
            "ftp_path": Setting.get("BACKUP_FTP_PATH", ""),
            "ftp_tls": Setting.get("BACKUP_FTP_TLS", "") == "1",
            "senha_zip": "",
        }

    def clean_senha_zip(self):
        senha = self.cleaned_data.get("senha_zip", "").strip()
        if senha and len(senha) < 8:
            raise forms.ValidationError("Use ao menos 8 caracteres.")
        return senha

    def save(self):
        cd = self.cleaned_data
        Setting.set("BACKUP_ATIVO", "1" if cd["ativo"] else "0", descricao="Backup automático ativo")
        Setting.set("BACKUP_FREQ", cd["freq"], descricao="Frequência do backup")
        Setting.set("BACKUP_HORA", str(cd["hora"]), descricao="Hora do backup")
        Setting.set("BACKUP_RETENCAO", str(cd["retencao"]), descricao="Retenção de backups")
        Setting.set(
            "BACKUP_INCLUIR_MEDIA", "1" if cd["tipo_backup"] == "completo" else "0",
            descricao="Backup inclui mídia",
        )
        Setting.set("BACKUP_EMAIL", "1" if cd["email"] else "0", descricao="Enviar backup por e-mail")
        Setting.set("BACKUP_EMAIL_PARA", cd["email_para"].strip(), descricao="E-mail de destino do backup")
        Setting.set("BACKUP_FTP", "1" if cd["ftp"] else "0", descricao="Enviar backup por FTP")
        Setting.set("BACKUP_FTP_HOST", cd["ftp_host"].strip(), descricao="FTP: servidor")
        Setting.set("BACKUP_FTP_PORT", str(cd["ftp_port"] or 21), descricao="FTP: porta")
        Setting.set("BACKUP_FTP_USER", cd["ftp_user"].strip(), descricao="FTP: usuário")
        if cd["ftp_pass"]:
            Setting.set("BACKUP_FTP_PASS", cd["ftp_pass"], descricao="FTP: senha", sensivel=True)
        Setting.set("BACKUP_FTP_PATH", cd["ftp_path"].strip(), descricao="FTP: diretório remoto")
        Setting.set("BACKUP_FTP_TLS", "1" if cd["ftp_tls"] else "0", descricao="FTP: FTPS")
        if cd["senha_zip"]:
            Setting.set("BACKUP_SENHA", cd["senha_zip"], descricao="Senha do backup zip", sensivel=True)
