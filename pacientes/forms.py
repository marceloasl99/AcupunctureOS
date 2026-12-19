from django import forms

from .models import Patient


class PatientForm(forms.ModelForm):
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
        }
