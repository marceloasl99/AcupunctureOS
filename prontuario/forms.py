from django import forms

from .models import Anamnesis, SessionNote


class AnamnesisForm(forms.ModelForm):
    class Meta:
        model = Anamnesis
        fields = ["audio", "transcricao"]
        widgets = {
            "transcricao": forms.Textarea(
                attrs={"rows": 8, "placeholder": "Ou cole/transcreva o texto da anamnese aqui"}
            ),
        }

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("audio") and not cleaned.get("transcricao"):
            raise forms.ValidationError("Envie um áudio ou informe a transcrição.")
        return cleaned


class SessionNoteForm(forms.ModelForm):
    subjetivo = forms.CharField(
        label="Subjetivo (relato do paciente)",
        widget=forms.Textarea(attrs={"rows": 3}),
        required=False,
    )
    objetivo = forms.CharField(
        label="Objetivo (observações)",
        widget=forms.Textarea(attrs={"rows": 3}),
        required=False,
    )
    avaliacao = forms.CharField(
        label="Avaliação",
        widget=forms.Textarea(attrs={"rows": 3}),
        required=False,
    )
    plano = forms.CharField(
        label="Plano / orientações",
        widget=forms.Textarea(attrs={"rows": 3}),
        required=False,
    )
    pontos = forms.CharField(
        label="Pontos aplicados",
        required=False,
        help_text="Separados por vírgula",
    )
    tecnicas = forms.CharField(
        label="Técnicas utilizadas",
        required=False,
        help_text="Ex: moxa, ventosa, auriculoterapia, eletro — separadas por vírgula",
    )

    class Meta:
        model = SessionNote
        fields = ["data", "eva_dor", "appointment"]
        widgets = {"data": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, patient=None, **kwargs):
        super().__init__(*args, **kwargs)
        if patient is not None:
            self.fields["appointment"].queryset = patient.appointments.all()
        payload = (self.instance.payload or {}) if self.instance and self.instance.pk else {}
        for name in ("subjetivo", "objetivo", "avaliacao", "plano"):
            self.fields[name].initial = payload.get(name, "")
        self.fields["pontos"].initial = ", ".join(payload.get("pontos", []))
        self.fields["tecnicas"].initial = ", ".join(payload.get("tecnicas", []))

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.payload = {
            "subjetivo": self.cleaned_data.get("subjetivo", ""),
            "objetivo": self.cleaned_data.get("objetivo", ""),
            "avaliacao": self.cleaned_data.get("avaliacao", ""),
            "plano": self.cleaned_data.get("plano", ""),
            "pontos": [
                p.strip() for p in self.cleaned_data.get("pontos", "").split(",") if p.strip()
            ],
            "tecnicas": [
                p.strip() for p in self.cleaned_data.get("tecnicas", "").split(",") if p.strip()
            ],
            # preserva insumos registrados na tela de atendimento
            "insumos": (self.instance.payload or {}).get("insumos", []),
        }
        if commit:
            instance.save()
        return instance
