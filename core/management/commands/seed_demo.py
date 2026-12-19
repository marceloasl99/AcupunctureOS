import datetime

from django.core.management.base import BaseCommand
from django.utils import timezone

from agenda.models import Appointment, SessionPackage
from comunicacao.models import Message
from pacientes.models import Patient
from prontuario.models import Anamnesis, SessionNote, TreatmentPlan


PACIENTES = [
    # nome, telefone, sexo, ano, tags, cpf, nome_fiscal, cep, endereco, numero, bairro, cidade, uf
    ("Maria Silva", "11987654321", "F", 1988, "ansiedade, insônia", "123.456.789-00", "Maria Silva Souza", "01310-100", "Av. Paulista", "1000", "Bela Vista", "São Paulo", "SP"),
    ("João Pereira", "11976543210", "M", 1975, "dor lombar", "234.567.890-11", "João Pereira Lima", "20040-020", "Rua da Assembleia", "50", "Centro", "Rio de Janeiro", "RJ"),
    ("Ana Costa", "11965432109", "F", 1995, "dor de cabeça, TPM", "345.678.901-22", "Ana Costa Mendes", "30110-000", "Av. Afonso Pena", "800", "Savassi", "Belo Horizonte", "MG"),
    ("Carlos Souza", "11954321098", "M", 1960, "digestão, fadiga", "456.789.012-33", "Carlos Souza Alves", "40020-000", "Rua Chile", "200", "Centro Histórico", "Salvador", "BA"),
    ("Fernanda Lima", "11943210987", "F", 1990, "dor no ombro", "567.890.123-44", "Fernanda Lima Rocha", "80010-000", "Rua XV de Novembro", "450", "Centro", "Curitiba", "PR"),
    ("Roberto Alves", "11932109876", "M", 1955, "joelhos, hipertensão", "678.901.234-55", "Roberto Alves Cardoso", "90010-000", "Rua dos Andradas", "100", "Centro Histórico", "Porto Alegre", "RS"),
    ("Juliana Rocha", "11921098765", "F", 1982, "enxaqueca", "789.012.345-66", "Juliana Rocha Pinto", "70040-010", "SCS Quadra 7", "100", "Asa Sul", "Brasília", "DF"),
    ("Pedro Santos", "11910987654", "M", 2000, "ansiedade, postura", "890.123.456-77", "Pedro Santos Nunes", "88010-000", "Rua Felipe Schmidt", "300", "Centro", "Florianópolis", "SC"),
]

LOCAIS = ["consultorio", "consultorio", "consultorio", "domicilio", "online"]

QUEIXAS = {
    "Maria Silva": "ansiedade e dificuldade para dormir há 8 meses",
    "João Pereira": "dor lombar crônica há 2 anos",
    "Ana Costa": "cefaleia tensional na região frontal",
}


class Command(BaseCommand):
    help = "Cria dados fictícios para testes (pacientes, agenda, prontuário)"

    def handle(self, *args, **options):
        hoje = timezone.localdate()
        agora = timezone.now()

        patients = []
        for nome, fone, sexo, ano, tags, cpf, nome_fiscal, cep, end, num, bairro, cidade, uf in PACIENTES:
            p, created = Patient.objects.get_or_create(
                telefone=fone,
                defaults={
                    "nome": nome,
                    "sexo": sexo,
                    "nascimento": datetime.date(ano, 1, 15),
                    "tags": tags,
                    "documento": cpf,
                    "nome_fiscal": nome_fiscal,
                    "cep": cep,
                    "endereco": end,
                    "numero": num,
                    "bairro": bairro,
                    "cidade": cidade,
                    "uf": uf,
                    "observacoes": "Paciente fictício para testes.",
                },
            )
            if not created and not p.documento:
                p.documento = cpf
                p.nome_fiscal = nome_fiscal
                p.cep = cep
                p.endereco = end
                p.numero = num
                p.bairro = bairro
                p.cidade = cidade
                p.uf = uf
                p.save()
            patients.append(p)
            self.stdout.write(f"  paciente {nome}: {'criado' if created else 'já existia'}")

        # Pacotes de exemplo (Maria: 5 sessões, João: 10 sessões)
        for p, total, valor in [(patients[0], 5, "450.00"), (patients[1], 10, "900.00")]:
            SessionPackage.objects.get_or_create(
                patient=p,
                total_sessoes=total,
                defaults={"valor_total": valor},
            )

        # Agendamentos: hoje e resto da semana, horários variados
        duracao = 50
        slots = [(9, 0), (10, 30), (14, 0), (15, 30), (16, 30)]
        idx = 0
        for offset in range(0, 7):
            dia = hoje + datetime.timedelta(days=offset)
            if dia.weekday() >= 6:  # fim de semana livre
                continue
            for h, m in slots[: 2 + (dia.weekday() % 3)]:
                if idx >= len(patients):
                    break
                inicio = timezone.make_aware(
                    datetime.datetime(dia.year, dia.month, dia.day, h, m)
                )
                paciente = patients[idx % len(patients)]
                local = LOCAIS[idx % len(LOCAIS)]
                pacote = (
                    paciente.pacotes.filter(status="ativo").first()
                    if idx % 3 == 0
                    else None
                )
                Appointment.objects.get_or_create(
                    patient=paciente,
                    inicio=inicio,
                    defaults={
                        "fim": inicio + datetime.timedelta(minutes=duracao),
                        "status": "agendado" if offset > 0 else "confirmado",
                        "origem": "seed",
                        "local": local,
                        "valor": None if pacote else "150.00",
                        "pacote": pacote,
                    },
                )
                idx += 1

        # Anamnese de exemplo para o primeiro paciente
        p0 = patients[0]
        anamnese, created = Anamnesis.objects.get_or_create(
            patient=p0,
            versao=1,
            defaults={
                "transcricao": (
                    "Paciente relata ansiedade e dificuldade para dormir há cerca de 8 meses. "
                    "Acorda várias vezes à noite, sente aperto no peito e preocupação constante. "
                    "Nega gestação, marcapasso e uso de anticoagulantes. "
                    "Usa escitalopram 10mg desde 2025. Apetite normal, fezes reguladas, "
                    "sensação de frio nas extremidades à noite."
                ),
                "payload": {
                    "queixa_principal": "ansiedade e insônia",
                    "historico_doenca": "há ~8 meses, com despertares noturnos",
                    "saude_geral": {
                        "medicamentos": "escitalopram 10mg",
                        "gestacao": None,
                    },
                    "seguranca": {
                        "anticoagulantes": False,
                        "marcapasso_ou_implante": False,
                    },
                    "mtc": {
                        "frio_calor": "sensação de frio nas extremidades à noite",
                        "sono": "acorda várias vezes",
                        "emocional": "preocupação constante, aperto no peito",
                    },
                    "perguntas_pendentes": ["ciclo menstrual", "histórico de tratamentos prévios"],
                },
                "status": "revisada",
            },
        )
        if created:
            self.stdout.write("  anamnese de exemplo criada")

        SessionNote.objects.get_or_create(
            patient=p0,
            data=hoje - datetime.timedelta(days=7),
            defaults={
                "payload": {
                    "subjetivo": "Refere melhora parcial do sono; ainda acorda 2x por noite.",
                    "pontos": ["VC6", "Yintang", "PC6", "LR3"],
                    "plano": "Manter protocolo, adicionar auriculoterapia na próxima sessão.",
                },
                "status": "assinada",
            },
        )

        TreatmentPlan.objects.get_or_create(
            patient=p0,
            versao=1,
            defaults={
                "status": "aprovado",
                "hipotese": "Estagnação de Qi do Fígado com Calor no Coração (MTC)",
                "principio_terapeutico": "Drenar Fígado, acalmar Shen",
                "pontos_sugeridos": [
                    {"ponto": "LR3", "funcao": "drena Fígado", "tecnica": "sedação"},
                    {"ponto": "PC6", "funcao": "acalma Shen, náusea", "tecnica": "neutra"},
                ],
                "objetivos": ["reduzir despertares noturnos", "melhorar qualidade do sono"],
                "texto": "Sessões semanais por 6-8 semanas, reavaliar na 4ª sessão.",
            },
        )

        Message.objects.get_or_create(
            patient=p0,
            tipo="lembrete",
            defaults={
                "corpo": "Olá! Passando para lembrar da sua consulta amanhã. Qualquer imprevisto, é só avisar por aqui.",
            },
        )

        self.stdout.write(self.style.SUCCESS("Dados fictícios criados com sucesso."))
