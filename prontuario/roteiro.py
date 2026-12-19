"""Roteiros guiados de anamnese.

Cada roteiro é uma lista de seções com campos. A chave pode usar notação
de ponto ("mtc.sono") para gravar em estrutura aninhada no payload JSON,
compatível com o schema produzido pela IA (ver ia/prompts.py).

Tipos de campo:
- texto: textarea livre
- curto: input de uma linha
- tri: select sim/não/não informado (gravado como True/False/None)
- escala: select numérico 0-10
"""

TRI_OPCOES = [("", "—"), ("sim", "Sim"), ("nao", "Não"), ("ns", "Não sei")]

ESCALA_OPCOES = [(str(i), str(i)) for i in range(11)]

CAMPOS_MTC = [
    {"chave": "mtc.frio_calor", "label": "Frio/calor (corpo, extremidades)", "tipo": "curto"},
    {"chave": "mtc.sudorese", "label": "Sudorese (noturna, espontânea, local)", "tipo": "curto"},
    {"chave": "mtc.cabeca_corpo", "label": "Cabeça/corpo (cefaleia, tontura, dores)", "tipo": "curto"},
    {"chave": "mtc.urina", "label": "Urina (cor, frequência, urgência)", "tipo": "curto"},
    {"chave": "mtc.fezes", "label": "Fezes (aspecto, frequência)", "tipo": "curto"},
    {"chave": "mtc.apetite_sede", "label": "Apetite, sede e preferências de sabor", "tipo": "curto"},
    {"chave": "mtc.sono", "label": "Sono (qualidade, latência, despertares)", "tipo": "curto"},
    {"chave": "mtc.energia", "label": "Energia/fadiga/disposição", "tipo": "curto"},
    {"chave": "mtc.emocional", "label": "Emocional (estresse, ansiedade, humor, ciclo)", "tipo": "curto"},
    {"chave": "mtc.observacoes", "label": "Outros sinais relevantes", "tipo": "curto"},
]

CAMPOS_SEGURANCA = [
    {"chave": "seguranca.anticoagulantes", "label": "Anticoagulantes/antiagregantes", "tipo": "tri"},
    {"chave": "seguranca.marcapasso_ou_implante", "label": "Marcapasso/implante eletrônico", "tipo": "tri"},
    {"chave": "seguranca.imunossupressao", "label": "Imunossupressão", "tipo": "tri"},
    {"chave": "seguranca.epilepsia", "label": "Epilepsia", "tipo": "tri"},
    {"chave": "seguranca.alergia_metais", "label": "Alergia a metais", "tipo": "tri"},
    {"chave": "saude_geral.gestacao", "label": "Gestação / tentando conceber", "tipo": "tri"},
]

ROTEIRO_INICIAL = [
    {
        "id": "queixa",
        "titulo": "1. Queixa principal",
        "instrucoes": "Pergunte o que traz o paciente, desde quando, o que desencadeou e o que melhora/piora.",
        "campos": [
            {"chave": "queixa_principal", "label": "Queixa nas palavras do paciente", "tipo": "texto"},
            {"chave": "queixa.desde_quando", "label": "Há quanto tempo", "tipo": "curto"},
            {"chave": "queixa.como_comecou", "label": "Como começou / o que desencadeou", "tipo": "texto"},
            {"chave": "queixa.melhora_piora", "label": "Fatores de melhora e piora", "tipo": "texto"},
            {"chave": "objetivos", "label": "O que o paciente espera do tratamento", "tipo": "texto"},
            {"chave": "eva_inicial", "label": "Intensidade da queixa hoje (0–10)", "tipo": "escala"},
        ],
    },
    {
        "id": "historia",
        "titulo": "2. História e tratamentos anteriores",
        "instrucoes": "Aprofunde a evolução da queixa e o que já foi tentado.",
        "campos": [
            {"chave": "historico_doenca", "label": "História da doença (início, duração, evolução)", "tipo": "texto"},
            {"chave": "tratamentos_anteriores", "label": "Tratamentos anteriores (acupuntura, fisioterapia, remédios etc.)", "tipo": "texto"},
        ],
    },
    {
        "id": "saude",
        "titulo": "3. Saúde geral e segurança",
        "instrucoes": "Dados de segurança são obrigatórios — definem contraindicações.",
        "campos": [
            {"chave": "saude_geral.medicamentos", "label": "Medicamentos em uso", "tipo": "texto"},
            {"chave": "saude_geral.alergias", "label": "Alergias", "tipo": "curto"},
            {"chave": "saude_geral.comorbidades", "label": "Doenças crônicas / comorbidades", "tipo": "texto"},
            {"chave": "saude_geral.cirurgias", "label": "Cirurgias prévias", "tipo": "curto"},
        ] + CAMPOS_SEGURANCA,
    },
    {
        "id": "rotina",
        "titulo": "4. Rotina e sinais (MTC)",
        "instrucoes": "Perguntas de medicina chinesa — adaptadas à queixa do paciente.",
        "campos": CAMPOS_MTC,
    },
    {
        "id": "observacao",
        "titulo": "5. Observação do profissional",
        "instrucoes": "Registre o que você observou na consulta (língua, pulso, postura, palpação).",
        "campos": [
            {"chave": "lingua.cor", "label": "Língua — cor", "tipo": "curto"},
            {"chave": "lingua.forma", "label": "Língua — forma", "tipo": "curto"},
            {"chave": "lingua.saburra", "label": "Língua — saburra", "tipo": "curto"},
            {"chave": "lingua.umidade", "label": "Língua — umidade", "tipo": "curto"},
            {"chave": "pulso", "label": "Pulso (Cun/Guan/Chi)", "tipo": "curto"},
            {"chave": "observacoes_profissional", "label": "Outras observações", "tipo": "texto"},
        ],
    },
]

ROTEIRO_RETORNO = [
    {
        "id": "evolucao",
        "titulo": "1. Evolução desde a última sessão",
        "instrucoes": "Mini-anamnese de retorno — atualize o quadro para ajustar o tratamento.",
        "campos": [
            {"chave": "eva_atual", "label": "Intensidade da queixa hoje (0–10)", "tipo": "escala"},
            {"chave": "queixa_atual", "label": "Como está a queixa principal", "tipo": "texto"},
            {"chave": "melhoras", "label": "O que melhorou desde a última sessão", "tipo": "texto"},
            {"chave": "pioras", "label": "O que piorou ou não mudou", "tipo": "texto"},
            {"chave": "novos_sintomas", "label": "Novos sintomas ou queixas", "tipo": "texto"},
        ],
    },
    {
        "id": "rotina",
        "titulo": "2. Rotina e sinais (atualização)",
        "campos": [
            {"chave": "mtc.sono", "label": "Sono", "tipo": "curto"},
            {"chave": "mtc.energia", "label": "Energia/disposição", "tipo": "curto"},
            {"chave": "mtc.apetite_sede", "label": "Apetite/sede", "tipo": "curto"},
            {"chave": "mtc.fezes", "label": "Fezes", "tipo": "curto"},
            {"chave": "mtc.emocional", "label": "Emocional/estresse", "tipo": "curto"},
            {"chave": "mtc.observacoes", "label": "Outros sinais", "tipo": "curto"},
        ],
    },
    {
        "id": "saude",
        "titulo": "3. Saúde e segurança (somente se mudou)",
        "campos": [
            {"chave": "saude_geral.medicamentos", "label": "Medicamentos (se mudou algo)", "tipo": "curto"},
            {"chave": "seguranca.gestacao_nova", "label": "Gestação confirmada/descartada", "tipo": "tri"},
            {"chave": "seguranca.novos_riscos", "label": "Novos riscos (coagulação, implante etc.)", "tipo": "curto"},
        ],
    },
    {
        "id": "observacao",
        "titulo": "4. Observação do profissional",
        "campos": [
            {"chave": "lingua.observacao", "label": "Língua (se observou mudanças)", "tipo": "curto"},
            {"chave": "pulso", "label": "Pulso", "tipo": "curto"},
            {"chave": "observacoes_profissional", "label": "Outras observações", "tipo": "texto"},
        ],
    },
]


def roteiro_para(tipo: str):
    return ROTEIRO_RETORNO if tipo == "retorno" else ROTEIRO_INICIAL


def get_nested(payload: dict, chave: str):
    atual = payload or {}
    for parte in chave.split("."):
        if not isinstance(atual, dict):
            return None
        atual = atual.get(parte)
    return atual


def set_nested(payload: dict, chave: str, valor):
    partes = chave.split(".")
    atual = payload
    for parte in partes[:-1]:
        if not isinstance(atual.get(parte), dict):
            atual[parte] = {}
        atual = atual[parte]
    atual[partes[-1]] = valor


def unset_nested(payload: dict, chave: str):
    partes = chave.split(".")
    atual = payload
    for parte in partes[:-1]:
        if not isinstance(atual, dict) or parte not in atual:
            return
        atual = atual[parte]
    atual.pop(partes[-1], None)


def limpar_vazio(valor):
    """Remove chaves vazias recursivamente para não poluir o payload."""
    if isinstance(valor, dict):
        return {k: limpar_vazio(v) for k, v in valor.items() if limpar_vazio(v) not in (None, "", {}, [])}
    if isinstance(valor, list):
        return [limpar_vazio(v) for v in valor]
    return valor


def valor_campo(bruto: str, tipo: str):
    """Converte o valor do POST para o tipo armazenado."""
    bruto = (bruto or "").strip()
    if not bruto:
        return None
    if tipo == "tri":
        return {"sim": True, "nao": False, "ns": None}.get(bruto, None)
    if tipo == "escala":
        try:
            return int(bruto)
        except ValueError:
            return bruto
    return bruto
