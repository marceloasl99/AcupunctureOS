from django import forms

from core.crypto import idx_telefone

from .models import Patient


class PatientForm(forms.ModelForm):
    telefone = forms.CharField(
        label="telefone (WhatsApp)",
        required=False,
        widget=forms.TextInput(attrs={"maxlength": 30}),
    )

    class Meta:
        model = Patient
        fields = [
            "nome",
            "telefone",
            "email",
            "nascimento",
            "sexo",
            "documento",
            "nome_fiscal",
            "cep",
            "endereco",
            "numero",
            "complemento",
            "bairro",
            "cidade",
            "uf",
            "gestante",
            "usa_anticoagulante",
            "tem_marcapasso",
            "alertas_saude",
            "custo_sessao_manual",
            "tags",
            "observacoes",
            "ativo",
        ]
        widgets = {
            "nascimento": forms.DateInput(attrs={"type": "date"}),
            "observacoes": forms.Textarea(attrs={"rows": 3}),
            "alertas_saude": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault("class", "form-check-input")
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault("class", "form-select form-select-sm")
            else:
                field.widget.attrs.setdefault("class", "form-control form-control-sm")

    def clean_telefone(self):
        return (self.cleaned_data.get("telefone") or "").strip()
