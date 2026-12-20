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

    def clean_telefone(self):
        telefone = self.cleaned_data.get("telefone", "")
        idx = idx_telefone(telefone)
        if idx:
            qs = Patient.objects.filter(telefone_idx=idx)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError("Já existe um paciente com este telefone.")
        return telefone
