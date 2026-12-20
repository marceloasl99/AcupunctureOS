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
    ("WHISPER_LOCAL_MODEL", "Modelo Whisper local (tiny/base/small)", False, "transcricao"),
    ("AUDIO_APAGAR_APOS_PROCESSAR", "Apagar áudio bruto após transcrever (1=sim, 0=não)", False, "transcricao"),
    ("AUDIO_RETENCAO_DIAS", "Conservar áudio por N dias (0=para sempre)", False, "transcricao"),
    # --- WhatsApp do escritório ---
    ("WHATSAPP_NUMERO", "Número do WhatsApp do escritório", False, "whatsapp"),
    ("WHATSAPP_NOME", "Nome de exibição no WhatsApp", False, "whatsapp"),
    ("MSG_ASSINATURA", "Assinatura das mensagens", False, "whatsapp"),
    ("MSG_CONFIRMACAO", "Modelo: confirmação de agendamento", False, "whatsapp"),
    ("MSG_LEMBRETE", "Modelo: lembrete de consulta", False, "whatsapp"),
    ("MSG_RETORNO", "Modelo: convite de retorno", False, "whatsapp"),
    ("MSG_PAGAMENTO", "Modelo: cobrança/pagamento", False, "whatsapp"),
    ("LEMBRETE_ANTECEDENCIA_H", "Lembrete: enviar X horas antes", False, "whatsapp"),
    # --- Preferências ---
    ("NOME_CONSULTORIO", "Nome do consultório", False, "preferencias"),
    ("SITE_WHATSAPP_NUMBER", "WhatsApp do site (legado)", False, "preferencias"),
    ("SESSAO_DURACAO_MIN", "Duração padrão da sessão (min)", False, "preferencias"),
    ("INTERVALO_ENTRE_SESSOES_MIN", "Intervalo entre sessões (min)", False, "preferencias"),
    ("AGENDA_HORA_INI", "Agenda: hora inicial do grid", False, "preferencias"),
    ("AGENDA_HORA_FIM", "Agenda: hora final do grid", False, "preferencias"),
    ("AGENDA_MOSTRAR_FDS", "Agenda: mostrar sábado/domingo (1=sim, 0=não)", False, "preferencias"),
    ("RETORNO_DIAS", "Reativação: dias sem sessão p/ sugerir retorno", False, "preferencias"),
    ("FINANCEIRO_IMPOSTO_PCT", "Imposto provisionado s/ entradas (%)", False, "preferencias"),
    # --- Backup ---
    ("BACKUP_ATIVO", "Backup automático ativo (1=sim, 0=não)", False, "backup"),
    ("BACKUP_FREQ", "Frequência do backup", False, "backup"),
    ("BACKUP_HORA", "Hora do backup (0-23)", False, "backup"),
    ("BACKUP_RETENCAO", "Manter últimos N backups no servidor", False, "backup"),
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

CHOICES_POR_CAMPO = {
    "LLM_PROVIDER": CHOICES_LLM_PROVIDER,
    "TRANSCRICAO_PROVIDER": CHOICES_TRANSCRICAO,
    "BACKUP_FREQ": CHOICES_BACKUP_FREQ,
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
                self.fields[field_name] = forms.ChoiceField(
                    label=label,
                    required=False,
                    choices=CHOICES_POR_CAMPO[chave],
                    initial=atual or next(iter(CHOICES_POR_CAMPO[chave]))[0],
                )
            elif sensivel:
                self.fields[field_name] = forms.CharField(
                    widget=forms.PasswordInput(render_value=True), **kwargs_field
                )
            elif chave.startswith("MSG_") or chave == "WHATSAPP_NOME":
                self.fields[field_name] = forms.CharField(
                    widget=forms.Textarea(attrs={"rows": 2}), **kwargs_field
                )
            else:
                self.fields[field_name] = forms.CharField(**kwargs_field)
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
