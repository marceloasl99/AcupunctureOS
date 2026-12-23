"""Catálogo dos 66 Protocolos Clássicos da Medicina Tradicional Chinesa (MTC) (56 sistêmicos + 10 auriculares).

Todos os códigos de pontos utilizam nomenclatura compatível com
`prontuario/pontos_mtc.py` (para plotagem automática no Mapa Anatômico SVG
da tela de atendimento e no visualizador da Biblioteca de Protocolos) e são
verificados automaticamente contra as regras de cautela na gestação
(`prontuario/contraindicacoes.py` + pontos auriculares com cautela).
"""

import re
import unicodedata

from .contraindicacoes import PONTOS_GESTACAO

# Pontos auriculares com cautela / contraindicação na gestação (normalizados sem acento)
PONTOS_AURICULARES_GESTACAO = {
    "AUR-SHENMEN": "Shenmen auricular — cautela na gestação (evitar estímulo forte no 1º trimestre).",
    "AUR-ENDOCRINO": "Endócrino auricular — cautela na gestação (atua sobre o eixo hormonal).",
    "AUR-SACRO": "Sacro/Cóccix auricular — cautela na gestação.",
}

# Mapeamento de códigos auriculares (normalizados) → ID no mapa SVG da Base MTC
AUR_ID_POR_CODIGO = {
    "AUR-SHENMEN": "shenmen",
    "AUR-SIMPATICO": "simpatico",
    "AUR-RIM": "rim",
    "AUR-FIGADO": "figado",
    "AUR-BACO": "baco",
    "AUR-ESTOMAGO": "estomago",
    "AUR-CORACAO": "coracao",
    "AUR-PULMAO": "pulmao",
    "AUR-ANSIEDADE": "ansiedade",
    "AUR-SUBCORTEX": "subcortex",
    "AUR-LOMBAR": "lombar",
    "AUR-CERVICAL": "cervical",
    "AUR-CIATICO": "ciatico",
    "AUR-FOME": "fome",
    "AUR-OLHO": "olho",
    "AUR-ENDOCRINO": "endocrino",
    "AUR-APICE": "apice",
    "AUR-BOCA": "boca_esofago",
    "AUR-ATM": "atm",
    "AUR-TEMPORAL": "temporal",
    "AUR-OCCIPITAL": "occipital",
    "AUR-FRONTAL": "frontal",
    "AUR-OMBRO": "ombro",
    "AUR-JOELHO": "joelho",
    "AUR-SACRO": "sacro",
    "AUR-PONTO ZERO": "ponto_zero",
    "AUR-ALERGIA": "apice",
}


def _norm_upper(txt: str) -> str:
    return (
        unicodedata.normalize("NFKD", txt or "")
        .encode("ascii", "ignore")
        .decode()
        .strip()
        .upper()
    )


_RAW_PROTOCOLOS: list[dict] = [
    # ---------- 1. Emocional, Shen & Sono (8) ----------
    {
        "id": "ansiedade_shen",
        "categoria": "Emocional, Shen & Sono",
        "nome": "Ansiedade & Agitação do Shen",
        "padrao_mtc": "Desarmonia do Coração / Hiperatividade do Shen",
        "indicacao": "Ansiedade generalizada, palpitações, aperto no peito, inquietação mental",
        "pontos": "VG20, EX-HN3, C7, CS6, VC17, BP6",
        "tecnicas": "agulhamento suave",
        "observacoes": "Retenção 20–30 min em ambiente silencioso. Respiração diafragmática ao retirar. Pode complementar com o protocolo auricular de Ansiedade.",
    },
    {
        "id": "panico_crise_ansiedade",
        "categoria": "Emocional, Shen & Sono",
        "nome": "Síndrome do Pânico & Crise Aguda de Ansiedade",
        "padrao_mtc": "Ascensão súbita do Qi do Coração/Fígado / Desenraizamento do Shen",
        "indicacao": "Crises de pânico, taquicardia emocional, sensação de falta de ar, medo súbito",
        "pontos": "CS6, C7, VC17, VG20, EX-HN3, R1",
        "tecnicas": "agulhamento muito suave e enraizador; pressão em R1 se agitação intensa",
        "observacoes": "Priorizar ambiente acolhedor e expiração prolongada. R1 pode ser feito com pressão/semente. Pode associar o protocolo auricular de Crise de Ansiedade.",
    },
    {
        "id": "insonia_coracao_baco",
        "categoria": "Emocional, Shen & Sono",
        "nome": "Insônia (Def. de Xue do Coração e Baço)",
        "padrao_mtc": "Deficiência de Qi/Xue do Baço e Coração",
        "indicacao": "Dificuldade para iniciar o sono, excesso de pensamentos, fadiga, memória fraca",
        "pontos": "C7, CS6, E36, BP6, B20, B15, EX-HN3",
        "tecnicas": "tonificação suave, moxa indireta opcional em E36",
        "observacoes": "Evitar estímulo forte à noite. Cautela com BP6 em gestantes.",
    },
    {
        "id": "insonia_coracao_rim",
        "categoria": "Emocional, Shen & Sono",
        "nome": "Insônia (Desarmonia Coração–Rim)",
        "padrao_mtc": "Fogo do Coração / Deficiência de Yin do Rim",
        "indicacao": "Acorda no meio da noite, calor palmar/plantar, sudorese noturna, boca seca",
        "pontos": "C7, R3, R6, R1, BP6, B23, VG20",
        "tecnicas": "nutrir Yin (tonificar R), sedar C7 suavemente",
        "observacoes": "Em R1, preferir pressão/semente se o paciente for muito sensível.",
    },
    {
        "id": "quatro_portoes_estresse",
        "categoria": "Emocional, Shen & Sono",
        "nome": "Estresse Agudo & Quatro Portões (Si Guan)",
        "padrao_mtc": "Estagnação de Qi do Fígado",
        "indicacao": "Estresse emocional, irritabilidade, tensão muscular generalizada, nó na garganta",
        "pontos": "IG4, F3, VG20, EX-HN3, CS6",
        "tecnicas": "sedação suave / harmônica",
        "observacoes": "Combinação clássica soberana para mover Qi e Xue sistemicamente. Evitar em gestação.",
    },
    {
        "id": "depressao_opressao_toracica",
        "categoria": "Emocional, Shen & Sono",
        "nome": "Depressão & Opressão Torácica",
        "padrao_mtc": "Estagnação de Qi no Aquecedor Superior e Fígado",
        "indicacao": "Tristeza persistente, suspiros frequentes, aperto no peito, desânimo",
        "pontos": "VC17, CS6, F3, C7, VG20, P7",
        "tecnicas": "agulhamento suave, respiração guiada",
        "observacoes": "Excelente associação com P7 quando houver componente de luto/tristeza retida.",
    },
    {
        "id": "burnout_nevoa_mental",
        "categoria": "Emocional, Shen & Sono",
        "nome": "Esgotamento (Burnout) & Névoa Mental",
        "padrao_mtc": "Deficiência de Qi/Yang do Baço e Rim + Mucosidade",
        "indicacao": "Exaustão profunda, dificuldade de concentração, sonolência diurna, cabeça pesada",
        "pontos": "VG20, EX-HN1, E36, E40, VC12, R3, B23",
        "tecnicas": "tonificação, moxa indireta em E36",
        "observacoes": "Sessões inicialmente leves para não depletar ainda mais pacientes muito cansados.",
    },
    {
        "id": "foco_memoria_tdah",
        "categoria": "Emocional, Shen & Sono",
        "nome": "Foco, Memória & Apoio Cognitivo",
        "padrao_mtc": "Insuficiência de Qi/Medula nutrindo o Cérebro + Mucosidade leve",
        "indicacao": "Dificuldade de concentração, esquecimentos, sobrecarga mental em estudos/trabalho",
        "pontos": "VG20, EX-HN1, VG24, EX-HN3, C7, E36, R3, E40",
        "tecnicas": "estímulo leve e estimulante (sem sedar em excesso)",
        "observacoes": "EX-HN1 (Sishencong) + VG24 clareiam o intelecto e ancoram o Shen.",
    },

    # ---------- 2. Dor & Musculoesquelético (13) ----------
    {
        "id": "lombalgia_cronica_rim",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Lombalgia Crônica (Def. do Rim)",
        "padrao_mtc": "Deficiência de Qi/Yang do Rim",
        "indicacao": "Dor lombar surda e persistente que melhora com calor e pressão, cansaço",
        "pontos": "B23, VG4, B52, B25, B40, R3, ASHI-LOMBAR",
        "tecnicas": "tonificação, moxa indireta em VG4/B23",
        "observacoes": "Em gestantes, remover moxa forte e manter agulhas superficiais.",
    },
    {
        "id": "lombalgia_aguda",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Lombalgia Aguda / Travamento",
        "padrao_mtc": "Estagnação aguda de Qi e Xue no canal da Bexiga",
        "indicacao": "Dor lombar aguda súbita após esforço, rigidez ao movimentar",
        "pontos": "B40, B60, ID3, VG26, B25, ASHI-LOMBAR",
        "tecnicas": "sedação distal com mobilização leve da lombar",
        "observacoes": "Evitar B60 na gestação. Pedir ao paciente movimentos suaves durante VG26/ID3.",
    },
    {
        "id": "lombociatalgia",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Lombociatalgia / Ciática",
        "padrao_mtc": "Bloqueio de Qi/Xue em Bexiga e Vesícula Biliar",
        "indicacao": "Dor lombar irradiada para glúteo, coxa lateral/posterior e perna",
        "pontos": "VB30, VB34, B40, B60, B23, B25, VB39",
        "tecnicas": "agulha longa em VB30, ventosa leve, eletro (se sem marcapasso)",
        "observacoes": "Evitar eletroacupuntura em marcapasso e evitar B60 na gestação.",
    },
    {
        "id": "piriforme_quadril",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Síndrome do Piriforme & Dor no Quadril",
        "padrao_mtc": "Estagnação de Qi/Xue nos canais Shaoyang/Taiyang glúteos",
        "indicacao": "Dor profunda no glúteo, irradiação posterior da coxa, piora ao sentar",
        "pontos": "VB30, VB31, VB34, B23, B40, B57, B60",
        "tecnicas": "agulha longa cuidadosa em VB30, liberação miofascial/ventosa",
        "observacoes": "Evitar eletro em marcapasso e B60 na gestação; complementar com alongamento suave.",
    },
    {
        "id": "dorsalgia_toracica",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Dorsalgia Torácica & Tensão Interescapular",
        "padrao_mtc": "Estagnação de Qi/Xue dorsal e tensão postural (Taiyang/Du Mai)",
        "indicacao": "Dor entre as escápulas, queimação torácica alta, fadiga postural",
        "pontos": "B15, B17, B18, ID11, ID14, VG12, VG9, EX-B2",
        "tecnicas": "punção oblíqua superficial + ventosa deslizante dorsal",
        "observacoes": "ATENÇÃO: punção sempre oblíqua/superficial na região torácica (evitar pneumotórax).",
    },
    {
        "id": "cervicalgia_torcicolo",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Cervicalgia & Torcicolo",
        "padrao_mtc": "Vento-Frio / Estagnação em Taiyang e Shaoyang",
        "indicacao": "Rigidez de nuca, dor cervical, limitação de rotação, tensão de trapézio",
        "pontos": "VB20, VB21, B10, VG14, ID3, B62, VB39, ASHI-CERVICAL",
        "tecnicas": "agulhamento superficial em VB21, ventosa deslizante",
        "observacoes": "Cautela com ápice pulmonar e contraindicação gestacional em VB21.",
    },
    {
        "id": "atm_bruxismo",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Disfunção da ATM & Bruxismo",
        "padrao_mtc": "Estagnação de Qi/Xue em Yangming/Shaoyang + tensão do Fígado",
        "indicacao": "Estalos ou dor na mandíbula, bruxismo noturno, rigidez facial e têmporas",
        "pontos": "E6, E7, TA17, ID19, IG4, F3, VB20",
        "tecnicas": "agulhamento suave facial + relaxamento mandibular",
        "observacoes": "Cautela com IG4 na gestação. Pedir ao paciente abrir/fechar levemente a boca para localizar E7. Pode associar o protocolo auricular de ATM/Bruxismo.",
    },
    {
        "id": "ombro_doloroso",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Ombro Doloroso / Bursite / Tendinite",
        "padrao_mtc": "Síndrome Bi (Vento-Frio-Umidade) no ombro",
        "indicacao": "Dor ao elevar o braço, capsulite adesiva, bursite subacromial",
        "pontos": "IG15, TA14, ID11, ID9, IG11, VB34, ASHI-OMBRO",
        "tecnicas": "agulhamento local + distal, ventosa, moxa",
        "observacoes": "Associar VB34 para relaxar tendões durante mobilização suave.",
    },
    {
        "id": "epicondilite_tunel_carpo",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Epicondilite, Punho & Túnel do Carpo",
        "padrao_mtc": "Estagnação de Qi/Xue nos canais do membro superior",
        "indicacao": "Cotovelo de tenista, dor no punho, formigamento nos dedos, LER/DORT",
        "pontos": "IG11, IG10, CS6, CS7, TA5, IG4, P7",
        "tecnicas": "agulhamento suave, moxa leve, laser/ventosa",
        "observacoes": "Em CS6, evitar atingir diretamente o nervo mediano (choque agudo).",
    },
    {
        "id": "dor_joelho_gonartrose",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Dor no Joelho / Gonartrose",
        "padrao_mtc": "Síndrome Bi / Deficiência de Rim e Fígado",
        "indicacao": "Artrose, dor medial ou anterior do joelho, rigidez ao subir escadas",
        "pontos": "EX-LE4, E35, E34, BP10, BP9, VB34, E36, ASHI-JOELHO",
        "tecnicas": "moxa / lâmpada TDP, agulhamento articular cuidadoso",
        "observacoes": "Assepsia rigorosa na região periarticular; excelente resposta com moxa em Frio.",
    },
    {
        "id": "entorse_tornozelo_aquiles",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Entorse de Tornozelo & Tendinite de Aquiles",
        "padrao_mtc": "Estagnação aguda/crônica de Qi/Xue nos canais do tornozelo",
        "indicacao": "Inchaço lateral/medial pós-entorse, dor no tendão calcâneo, instabilidade",
        "pontos": "VB40, E41, B60, B62, R3, BP6, VB34",
        "tecnicas": "fase aguda: pontos distais/contralaterais; fase subaguda: local suave + moxa",
        "observacoes": "Evitar B60/BP6 em gestantes. Avaliar sinais de fratura antes de tratar.",
    },
    {
        "id": "fascite_plantar_esporao",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Fascite Plantar & Esporão de Calcâneo",
        "padrao_mtc": "Deficiência de Rim + Estagnação de Qi/Xue na sola do pé",
        "indicacao": "Dor aguda no calcanhar ao acordar e dar os primeiros passos, rigidez plantar",
        "pontos": "R3, B60, B57, R1, BP6, VB34, EX-LE10",
        "tecnicas": "tonificar Rim + dispersar canal da Bexiga, moxa suave em R3/B57",
        "observacoes": "B57 relaxa a panturrilha reduzindo a tração sobre a fáscia plantar. Cautela com B60/BP6 na gestação.",
    },
    {
        "id": "fibromialgia_dores_difusas",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Fibromialgia & Dores Difusas",
        "padrao_mtc": "Estagnação de Qi do Fígado + Def. de Qi/Xue",
        "indicacao": "Dor muscular difusa, fadiga, sono não reparador, rigidez matinal",
        "pontos": "IG4, F3, VB34, E36, BP6, CS6, VG20, C7",
        "tecnicas": "estímulo muito suave, progressivo",
        "observacoes": "Iniciar com poucos pontos (4–6) para evitar crise de exacerbação inicial.",
    },

    # ---------- 3. Cefaleias, Enxaqueca & Neurologia (7) ----------
    {
        "id": "enxaqueca_shaoyang",
        "categoria": "Cefaleias & Neurologia",
        "nome": "Enxaqueca Temporal (Shaoyang / Yang Fígado)",
        "padrao_mtc": "Ascensão de Yang do Fígado / Estagnação Shaoyang",
        "indicacao": "Dor pulsátil unilateral ou nas têmporas, fotofobia, náusea, irritabilidade",
        "pontos": "EX-HN5, VB20, TA5, VB41, F3, E8, CS6",
        "tecnicas": "sedação distal (F3, VB41, TA5)",
        "observacoes": "Par clássico TA5 + VB41 desbloqueia toda a cadeia lateral Shaoyang.",
    },
    {
        "id": "cefaleia_frontal_yangming",
        "categoria": "Cefaleias & Neurologia",
        "nome": "Cefaleia Frontal / Sinusite (Yangming)",
        "padrao_mtc": "Calor/Umidade no Estômago ou Vento frontal",
        "indicacao": "Peso ou dor na testa e sobrancelhas, congestão nasal, dor facial",
        "pontos": "EX-HN3, B2, VB14, IG4, IG20, E44, E40",
        "tecnicas": "agulhamento superficial na face, sedar IG4/E44",
        "observacoes": "Cautela com IG4 na gestação. Usar punção subcutânea em B2 e EX-HN3.",
    },
    {
        "id": "cefaleia_occipital_tensional",
        "categoria": "Cefaleias & Neurologia",
        "nome": "Cefaleia Occipital / Tensional (Taiyang)",
        "padrao_mtc": "Invasão de Vento-Frio ou tensão muscular em Taiyang",
        "indicacao": "Dor da nuca irradiando para o topo, rigidez cervical por estresse/tela",
        "pontos": "VB20, B10, VG16, ID3, B62, B60, VB21",
        "tecnicas": "dispersão suave, massagem/liberação miofascial",
        "observacoes": "Evitar VB21 e B60 em gestantes; atenção ao forame magno em VB20.",
    },
    {
        "id": "cefaleia_vertex_jueyin",
        "categoria": "Cefaleias & Neurologia",
        "nome": "Cefaleia no Vértex (Jueyin)",
        "padrao_mtc": "Deficiência de Xue do Fígado ou Fogo ascendendo ao vértex",
        "indicacao": "Dor no topo da cabeça, tontura, fadiga visual",
        "pontos": "VG20, EX-HN1, F3, F8, BP6, E36",
        "tecnicas": "harmônica / nutrir Xue se dor surda",
        "observacoes": "Se dor melhora deitada/pressionando, priorizar tonificação (F8, E36).",
    },
    {
        "id": "paralisia_facial_bell",
        "categoria": "Cefaleias & Neurologia",
        "nome": "Paralisia Facial Periférica (Bell)",
        "padrao_mtc": "Invasão de Vento-Frio nos canais da face",
        "indicacao": "Assimetria facial súbita, dificuldade de fechar o olho ou sorrir",
        "pontos": "E4, E6, E7, TA17, IG20, B2, VB14, IG4, E36",
        "tecnicas": "agulhamento superficial suave sem eletro na fase aguda",
        "observacoes": "Sempre confirmar avaliação médica (excluir AVC). Estimulação leve na 1ª semana.",
    },
    {
        "id": "neuralgia_trigemeo",
        "categoria": "Cefaleias & Neurologia",
        "nome": "Neuralgia do Trigêmeo",
        "padrao_mtc": "Vento-Calor / Fogo do Fígado e Estômago nos canais faciais",
        "indicacao": "Dor em choque unilateral na face (fronte, maxilar ou mandíbula)",
        "pontos": "EX-HN5, E2, E4, E6, E7, IG4, F3, E44, VB20",
        "tecnicas": "estímulo muito leve/distal em crise; evitar gatilhos cutâneos dolorosos",
        "observacoes": "Usar pontos distais (IG4, F3, E44) primeiro quando o toque facial dispara choque.",
    },
    {
        "id": "neuropatia_formigamento",
        "categoria": "Cefaleias & Neurologia",
        "nome": "Neuropatia Periférica & Formigamento",
        "padrao_mtc": "Deficiência de Qi/Xue ou obstrução de Luo nas extremidades",
        "indicacao": "Formigamento, dormência ou queimação em mãos e pés (pós-liberação médica)",
        "pontos": "EX-UE9, EX-LE10, IG11, IG4, E36, BP6, VB34, VB39",
        "tecnicas": "agulhamento superficial + moxa suave se Frio/deficiência",
        "observacoes": "Cuidado redobrado em diabéticos com sensibilidade reduzida (risco de queimadura/infecção).",
    },

    # ---------- 4. Respiratório & Imunidade (5) ----------
    {
        "id": "resfriado_vento_frio",
        "categoria": "Respiratório & Imunidade",
        "nome": "Resfriado Inicial (Vento-Frio)",
        "padrao_mtc": "Invasão de Vento-Frio no exterior (Taiyang/Pulmão)",
        "indicacao": "Coriza clara, espirros, calafrios, dor no corpo, ausência de suor",
        "pontos": "VG14, VB20, B12, P7, IG4, B13",
        "tecnicas": "dispersão superficial, ventosa dorsal leve, moxa",
        "observacoes": "Quanto mais cedo intervir (primeiras 48h), melhor a resposta.",
    },
    {
        "id": "rinite_sinusite",
        "categoria": "Respiratório & Imunidade",
        "nome": "Rinite Alérgica & Sinusite",
        "padrao_mtc": "Deficiência de Wei Qi (P/BP) + Vento nasal",
        "indicacao": "Nariz entupido, espirros matinais, coceira nasal, pressão facial",
        "pontos": "IG20, EX-HN3, B2, IG4, P7, E36, B13",
        "tecnicas": "agulhamento suave, moxa indireta entre crises",
        "observacoes": "Fora da crise, reforçar prevenção com E36, B13 e P9.",
    },
    {
        "id": "asma_tosse_cronica",
        "categoria": "Respiratório & Imunidade",
        "nome": "Asma & Tosse Crônica",
        "padrao_mtc": "Deficiência de Qi do Pulmão e Rim",
        "indicacao": "Falta de ar crônica, chiado, tosse recorrente, cansaço respiratório",
        "pontos": "B13, P1, VC17, P9, R3, E36, B23",
        "tecnicas": "tonificação, punção oblíqua segura no tórax/dorso",
        "observacoes": "ATENÇÃO: evitar pneumotórax em P1, B13 e VC17. Manter broncodilatador médico.",
    },
    {
        "id": "tosse_mucosidade",
        "categoria": "Respiratório & Imunidade",
        "nome": "Tosse com Mucosidade / Fleuma",
        "padrao_mtc": "Umidade-Fleuma obstruindo o Pulmão",
        "indicacao": "Tosse produtiva, secreção espessa, peito carregado, peso corporal",
        "pontos": "E40, P5, P7, B13, VC12, BP9, VC17",
        "tecnicas": "transformar fleuma (E40 + BP9), ventosa",
        "observacoes": "Orientar redução temporária de laticínios e açúcares refinados.",
    },
    {
        "id": "imunidade_wei_qi",
        "categoria": "Respiratório & Imunidade",
        "nome": "Fortalecimento da Imunidade (Wei Qi)",
        "padrao_mtc": "Deficiência de Qi Defensivo (P / BP / R)",
        "indicacao": "Infecções de repetição, cansaço sazonal, prevenção pré-inverno",
        "pontos": "E36, P9, IG11, VG14, VC6, B13, B23",
        "tecnicas": "tonificação + moxa indireta em E36 e VC6",
        "observacoes": "Ideal em ciclos preventivos mensais ou troca de estação.",
    },

    # ---------- 5. Digestivo & Metabólico (6) ----------
    {
        "id": "gastrite_refluxo",
        "categoria": "Digestivo & Metabólico",
        "nome": "Gastrite, Azia & Refluxo",
        "padrao_mtc": "Fígado invadindo o Estômago / Qi Rebelde",
        "indicacao": "Queimação epigástrica, refluxo, eructação, dor gástrica pior com estresse",
        "pontos": "VC12, CS6, E36, F3, E44, BP4, B21",
        "tecnicas": "harmonizar Aquecedor Médio, sedar F3",
        "observacoes": "O par clássico CS6 + BP4 abre Chong Mai e acalma o estômago.",
    },
    {
        "id": "nausea_enjoo_seguro",
        "categoria": "Digestivo & Metabólico",
        "nome": "Náusea, Enjoo & Cinetose (Seguro p/ Gestação)",
        "padrao_mtc": "Qi Rebelde do Estômago",
        "indicacao": "Enjoo matinal, náusea pós-operatória/medicamentosa, enjoo em viagens",
        "pontos": "CS6, E36, VC12, BP4, EX-HN3",
        "tecnicas": "estímulo suave em CS6 (ou acupressão/pulseira)",
        "observacoes": "SEGURO NA GESTAÇÃO (sem IG4, BP6, B60, VB21 ou VC3–VC7).",
    },
    {
        "id": "digestao_def_baco",
        "categoria": "Digestivo & Metabólico",
        "nome": "Digestão Lenta & Deficiência do Baço",
        "padrao_mtc": "Deficiência de Qi do Baço",
        "indicacao": "Distensão pós-refeição, sono após comer, fezes amolecidas, cansaço",
        "pontos": "E36, BP3, VC12, VC6, B20, B21, E25",
        "tecnicas": "tonificação + moxa indireta abdominal",
        "observacoes": "Orientar preferência por alimentos mornos e cozidos.",
    },
    {
        "id": "constipacao_intestinal",
        "categoria": "Digestivo & Metabólico",
        "nome": "Constipação Intestinal",
        "padrao_mtc": "Secura/Calor ou estagnação de Qi no IG",
        "indicacao": "Intestino preso, evacuação ressecada, distensão abdominal baixa",
        "pontos": "E25, B25, TA5, E37, R6, IG11, IG4",
        "tecnicas": "estímulo moderado abdominal + distal",
        "observacoes": "R6 umedece os intestinos em constipação crônica por secura.",
    },
    {
        "id": "sii_diarreia",
        "categoria": "Digestivo & Metabólico",
        "nome": "Síndrome do Intestino Irritável (SII)",
        "padrao_mtc": "Desarmonia Fígado–Baço",
        "indicacao": "Alternância entre diarreia e constipação, cólica abdominal com estresse",
        "pontos": "E25, E36, VC12, F3, BP6, B18, B20, CS6",
        "tecnicas": "harmonização suave",
        "observacoes": "Excelente resposta quando associado à regulação do sono e ansiedade.",
    },
    {
        "id": "umidade_retencao_hidrica",
        "categoria": "Digestivo & Metabólico",
        "nome": "Umidade, Inchaço & Retenção Hídrica",
        "padrao_mtc": "Acúmulo de Umidade / Mucosidade por def. do Baço",
        "indicacao": "Pernas pesadas, edema vespertino, língua com marcas dentárias",
        "pontos": "BP9, E40, E36, BP6, VC12, B20",
        "tecnicas": "agulhamento para tonificar Baço e drenar Umidade",
        "observacoes": "Atenção ao uso de BP6 em gestação; avaliar causa clínica se edema assimétrico.",
    },
    {
        "id": "moxa_frio_abdominal",
        "categoria": "Digestivo & Metabólico",
        "nome": "Moxabustão p/ Frio Abdominal & Diarreia Crônica",
        "padrao_mtc": "Deficiência de Yang do Baço e Rim com Frio Interno",
        "indicacao": "Abdome frio, cólica que melhora com calor, fezes amolecidas matinais, fadiga",
        "pontos": "VC8, VC6, VC12, E25, E36, B20",
        "tecnicas": "moxabustão indireta (bastão ou com gengibre/sal em VC8 — NÃO agulhar VC8)",
        "observacoes": "Protocolo clássico exclusivamente com moxa. Monitorar distância/calor para evitar queimaduras. Cautela com VC6 na gestação.",
    },

    # ---------- 6. Saúde da Mulher & Ginecologia (7) ----------
    {
        "id": "tpm_figado",
        "categoria": "Saúde da Mulher & Ginecologia",
        "nome": "TPM (Estagnação de Qi do Fígado)",
        "padrao_mtc": "Estagnação de Qi do Fígado",
        "indicacao": "Irritabilidade pré-menstrual, mamas doloridas, inchaço, choro fácil",
        "pontos": "F3, VB41, BP6, CS6, VC17, F14, B18",
        "tecnicas": "iniciar 7–10 dias antes da menstruação",
        "observacoes": "Desbloqueio suave do peito e hipocôndrios (VC17 + F14).",
    },
    {
        "id": "dismenorreia_colica",
        "categoria": "Saúde da Mulher & Ginecologia",
        "nome": "Dismenorreia / Cólica Menstrual",
        "padrao_mtc": "Estagnação de Qi/Xue ou Frio no Útero",
        "indicacao": "Cólicas menstruais moderadas/intensas, coágulos, alívio com bolsa quente",
        "pontos": "BP6, BP10, VC4, VC6, B32, F3, E28",
        "tecnicas": "moxa em VC4/VC6/B32 se Frio",
        "observacoes": "CONTRAINDICADO se suspeita de gravidez (BP6, VC4, VC6, B32).",
    },
    {
        "id": "fertilidade_regulacao_ciclo",
        "categoria": "Saúde da Mulher & Ginecologia",
        "nome": "Suporte à Fertilidade & Regulação do Ciclo",
        "padrao_mtc": "Deficiência de Rim/Xue / Desarmonia Chong e Ren Mai",
        "indicacao": "Ciclos irregulares, fase lútea curta, apoio complementar para tentantes",
        "pontos": "VC4, VC6, E28, BP6, R3, R6, B23, F3",
        "tecnicas": "tonificação suave; moxa em VC4/E28 na fase folicular (sem gravidez confirmada)",
        "observacoes": "CONTRAINDICADO após confirmação de gestação. Ajustar pontos conforme fase do ciclo.",
    },
    {
        "id": "climaterio_fogachos",
        "categoria": "Saúde da Mulher & Ginecologia",
        "nome": "Climatério & Fogachos (Menopausa)",
        "padrao_mtc": "Deficiência de Yin do Rim e Fígado",
        "indicacao": "Ondas de calor, sudorese noturna, insônia, ressecamento, irritabilidade",
        "pontos": "R3, R6, BP6, C7, CS6, F3, B23, VG20",
        "tecnicas": "nutrir Yin com retenção tranquila (20–30 min)",
        "observacoes": "Reduzir moxa se fogachos intensos.",
    },
    {
        "id": "gestacao_suporte_seguro",
        "categoria": "Saúde da Mulher & Ginecologia",
        "nome": "Suporte Seguro na Gestação (Enjoo / Lombar)",
        "padrao_mtc": "Protocolo seguro sem pontos proibidos",
        "indicacao": "Náusea gestacional, lombalgia leve, ansiedade, cansaço na gravidez",
        "pontos": "CS6, E36, C7, B23, B52, VB34, VG20, EX-HN3",
        "tecnicas": "agulhamento superficial e suave, sem eletroacupuntura",
        "observacoes": "SEGURO NA GESTAÇÃO (sem IG4, BP6, B60, B67, VB21, VC3–7 ou B31–34). Validar sempre trimestre e obstetra.",
    },
    {
        "id": "preparo_parto_termo",
        "categoria": "Saúde da Mulher & Ginecologia",
        "nome": "Preparo Natural para Parto (≥39 sem.)",
        "padrao_mtc": "Descida do Qi/Xue uterino (exclusivo a termo)",
        "indicacao": "Apoio à maturação cervical e relaxamento pélvico no final da gestação",
        "pontos": "IG4, BP6, B60, B67, B32",
        "tecnicas": "agulhamento suave (NUNCA usar antes de 39 semanas)",
        "observacoes": "⚠ USO EXCLUSIVO EM GESTAÇÃO A TERMO (≥39 semanas) E COM LIBERAÇÃO OBSTÉTRICA EXPRESSA.",
    },
    {
        "id": "fadiga_pos_parto",
        "categoria": "Saúde da Mulher & Ginecologia",
        "nome": "Fadiga Pós-Parto & Recuperação",
        "padrao_mtc": "Deficiência de Qi e Xue pós-parto",
        "indicacao": "Cansaço intenso, tristeza leve, baixa disposição, recuperação física",
        "pontos": "E36, BP6, BP10, VC17, VC12, B20, B23, C7",
        "tecnicas": "tonificação suave, moxa leve se ausência de febre",
        "observacoes": "Confirmar cicatrização e acompanhamento obstétrico. VC17 também apoia lactação.",
    },

    # ---------- 7. Cardiovascular, Circulação & Vitalidade (4) ----------
    {
        "id": "hipertensao_complementar",
        "categoria": "Cardiovascular & Vitalidade",
        "nome": "Hipertensão (Suporte Complementar)",
        "padrao_mtc": "Hiperatividade de Yang do Fígado",
        "indicacao": "Apoio complementar em pressão elevada, cabeça quente, tensão",
        "pontos": "F3, IG11, E36, VB20, R3, CS6, VG20",
        "tecnicas": "sedar suavemente F3/IG11, nutrir R3",
        "observacoes": "NUNCA substituir medicação anti-hipertensiva prescrita.",
    },
    {
        "id": "palpitacoes_funcionais",
        "categoria": "Cardiovascular & Vitalidade",
        "nome": "Palpitações Funcionais (Estresse)",
        "padrao_mtc": "Deficiência de Qi/Xue ou agitação do Coração",
        "indicacao": "Coração acelerado por estresse/ansiedade (após liberação cardiológica)",
        "pontos": "CS6, C7, VC17, B15, E36, BP6",
        "tecnicas": "estímulo muito suave, ambiente calmo",
        "observacoes": "Descartar causas orgânicas; evitar eletro próximo ao precórdio.",
    },
    {
        "id": "tontura_vertigem",
        "categoria": "Cardiovascular & Vitalidade",
        "nome": "Tontura, Vertigem & Labirintite",
        "padrao_mtc": "Mucosidade obstruindo orifícios / Yang do Fígado",
        "indicacao": "Vertigem postural, sensação de flutuação, náusea, cabeça pesada",
        "pontos": "E40, CS6, VB20, VG20, F3, E36, TA17",
        "tecnicas": "agulhamento suave com paciente bem apoiado",
        "observacoes": "Investigar sinais neurológicos focais (encaminhar se presente).",
    },
    {
        "id": "zumbido_tinnitus",
        "categoria": "Cardiovascular & Vitalidade",
        "nome": "Zumbido (Tinnitus)",
        "padrao_mtc": "Def. de Rim (crônico) ou Fogo de F/VB (agudo)",
        "indicacao": "Apito ou chiado no ouvido, pior ao silêncio ou sob estresse",
        "pontos": "ID19, TA17, TA5, VB20, R3, B23, VB41",
        "tecnicas": "local + distal bilateral",
        "observacoes": "Avaliar com otorrinolaringologista; requer consistência (8–12 sessões).",
    },

    # ---------- 8. Dermatologia & Alergias (2) ----------
    {
        "id": "urticaria_eczema",
        "categoria": "Dermatologia & Alergias",
        "nome": "Urticária, Eczema & Prurido",
        "padrao_mtc": "Calor no Sangue + Vento na pele",
        "indicacao": "Coceira na pele, placas avermelhadas, alergia cutânea recorrente",
        "pontos": "IG11, BP10, BP6, E36, B17, P7, F3",
        "tecnicas": "refrescar o Sangue (IG11 + BP10 + B17)",
        "observacoes": "Evitar agulhar diretamente sobre lesões abertas ou infectadas.",
    },
    {
        "id": "acne_umidade_calor",
        "categoria": "Dermatologia & Alergias",
        "nome": "Acne & Umidade-Calor Cutânea",
        "padrao_mtc": "Calor no Pulmão e Estômago / Umidade",
        "indicacao": "Acne inflamatória, oleosidade facial, piora com doces/estresse",
        "pontos": "IG11, IG4, E44, BP9, E40, E36, B13",
        "tecnicas": "dispersar Calor, ajustar alimentação",
        "observacoes": "Reduzir açúcar, frituras e laticínios potencia resultado.",
    },

    # ---------- 9. Urologia & Energia Vital (2) ----------
    {
        "id": "cistite_desconforto_urinario",
        "categoria": "Urologia & Energia Vital",
        "nome": "Cistite Recorrente & Desconforto Urinário",
        "padrao_mtc": "Umidade-Calor na Bexiga",
        "indicacao": "Ardência leve ao urinar, urgência miccional, desconforto suprapúbico recorrente",
        "pontos": "VC3, BP9, BP6, B28, R3, F3",
        "tecnicas": "drenar Umidade-Calor; orientar hidratação",
        "observacoes": "Febre ou dor lombar intensa exigem avaliação médica (suspeita de pielonefrite). Contraindicado em gestação (VC3/BP6).",
    },
    {
        "id": "fadiga_yang_rim",
        "categoria": "Urologia & Energia Vital",
        "nome": "Fadiga Crônica, Baixa Libido & Def. Yang do Rim",
        "padrao_mtc": "Deficiência de Yang e Jing do Rim (Mingmen)",
        "indicacao": "Aversão ao frio, mãos/pés gelados, baixa libido, noctúria, esgotamento",
        "pontos": "VG4, B23, B52, VC4, VC6, R3, R7, E36",
        "tecnicas": "tonificação + moxa indireta em VG4/B23/VC4",
        "observacoes": "Sessões regulares semanais fortalecem gradualmente o fogo vital (Mingmen). Contraindicado em gestação (VC4/VC6).",
    },
    {
        "id": "moxa_longevidade_vitalidade",
        "categoria": "Urologia & Energia Vital",
        "nome": "Moxabustão Preventiva & Longevidade",
        "padrao_mtc": "Tonificação do Qi Original (Yuan Qi) e Wei Qi",
        "indicacao": "Prevenção de adoecimento, recuperação de convalescença, frio sistêmico, baixa imunidade",
        "pontos": "E36, VC6, VC8, VG4, B23",
        "tecnicas": "moxabustão indireta (bastão ou caixa de moxa — NÃO agulhar VC8)",
        "observacoes": "Clássico da MTC para fortalecimento constitucional e longevidade. Contraindicado em febre aguda ou gestação (VC6).",
    },

    # ---------- 10. Auriculoterapia (10 protocolos puros) ----------
    {
        "id": "aur_ansiedade_insonia",
        "categoria": "Auriculoterapia",
        "nome": "Auricular: Ansiedade, Estresse & Insônia",
        "padrao_mtc": "Triângulo Cibernético + Eixo Shen",
        "indicacao": "Apoio contínuo entre sessões para ansiedade, estresse e sono",
        "pontos": "Aur-Shenmen, Aur-Rim, Aur-Simpático, Aur-Coração, Aur-Subcórtex, Aur-Ansiedade",
        "tecnicas": "sementes de mostarda/vaccaria ou esfera cristal",
        "observacoes": "Trocar em 5–7 dias; estimular 3×/dia por 20–30 segundos.",
    },
    {
        "id": "aur_lombalgia_ciatica",
        "categoria": "Auriculoterapia",
        "nome": "Auricular: Lombalgia & Ciatalgia",
        "padrao_mtc": "Triângulo Cibernético + Coluna/Ciático",
        "indicacao": "Manutenção analgésica lombar e ciática entre sessões sistêmicas",
        "pontos": "Aur-Shenmen, Aur-Rim, Aur-Simpático, Aur-Lombar, Aur-Ciático",
        "tecnicas": "sementes ou esferas (orelha do lado doloroso)",
        "observacoes": "Assepsia prévia com álcool 70%; descanso de 24h entre trocas.",
    },
    {
        "id": "aur_cervical_enxaqueca",
        "categoria": "Auriculoterapia",
        "nome": "Auricular: Cervicalgia & Enxaqueca",
        "padrao_mtc": "Triângulo + Eixo Fígado/Cervical",
        "indicacao": "Tensão cervical, enxaqueca, estresse visual",
        "pontos": "Aur-Shenmen, Aur-Rim, Aur-Cervical, Aur-Fígado, Aur-Subcórtex",
        "tecnicas": "sementes ou esferas auriculares",
        "observacoes": "Evitar pressão muito forte em crises de vertigem aguda.",
    },
    {
        "id": "aur_digestao_apetite",
        "categoria": "Auriculoterapia",
        "nome": "Auricular: Digestão & Controle de Apetite",
        "padrao_mtc": "Triângulo + Eixo Baço/Estômago/Fome",
        "indicacao": "Gastrite leve, ansiedade alimentar, apoio em reeducação alimentar",
        "pontos": "Aur-Shenmen, Aur-Simpático, Aur-Estômago, Aur-Baço, Aur-Fígado, Aur-Fome",
        "tecnicas": "sementes auriculares",
        "observacoes": "Pressionar ponto Fome 15 min antes das principais refeições.",
    },
    {
        "id": "aur_tabagismo_nada",
        "categoria": "Auriculoterapia",
        "nome": "Auricular: Compulsão & Tabagismo (NADA)",
        "padrao_mtc": "Protocolo Internacional NADA (5 pontos + Boca)",
        "indicacao": "Apoio à cessação do tabagismo, compulsão oral e manejo de abstinência",
        "pontos": "Aur-Shenmen, Aur-Simpático, Aur-Rim, Aur-Fígado, Aur-Pulmão, Aur-Boca",
        "tecnicas": "sementes/esferas ou agulhas semipermanentes bilaterais",
        "observacoes": "Protocolo de suporte clássico NADA; trocar a cada 5–7 dias com descanso de 24h.",
    },
    {
        "id": "aur_ginecologia_climaterio",
        "categoria": "Auriculoterapia",
        "nome": "Auricular: TPM, Cólica & Climatério",
        "padrao_mtc": "Triângulo + Eixo Endócrino/Fígado/Baço",
        "indicacao": "Suporte hormonal feminino, TPM, dismenorreia e ondas de calor",
        "pontos": "Aur-Shenmen, Aur-Endócrino, Aur-Rim, Aur-Fígado, Aur-Baço, Aur-Subcórtex",
        "tecnicas": "sementes ou esferas auriculares",
        "observacoes": "Cautela na gestação (Shenmen/Endócrino).",
    },
    {
        "id": "aur_panico_estresse",
        "categoria": "Auriculoterapia",
        "nome": "Auricular: Crise de Ansiedade & Estresse Agudo",
        "padrao_mtc": "Triângulo + Ponto Zero + Eixo Shen",
        "indicacao": "Alívio complementar entre sessões em crises de pânico, taquicardia emocional e sobrecarga",
        "pontos": "Aur-Shenmen, Aur-Ponto Zero, Aur-Simpático, Aur-Coração, Aur-Subcórtex, Aur-Ansiedade",
        "tecnicas": "sementes de mostarda/vaccaria ou esfera cristal",
        "observacoes": "Orientar o paciente a pressionar suavemente o Ponto Zero + Shenmen durante respiração lenta.",
    },
    {
        "id": "aur_atm_bruxismo",
        "categoria": "Auriculoterapia",
        "nome": "Auricular: ATM, Bruxismo & Tensão Facial",
        "padrao_mtc": "Triângulo + Eixo ATM/Cervical/Fígado",
        "indicacao": "Bruxismo noturno, estalos na mandíbula, dor miofascial facial",
        "pontos": "Aur-Shenmen, Aur-Rim, Aur-ATM, Aur-Cervical, Aur-Fígado, Aur-Subcórtex",
        "tecnicas": "sementes ou esferas auriculares (preferencialmente no lado mais tenso)",
        "observacoes": "Trocar a cada 5–7 dias com descanso de 24h entre trocas.",
    },
    {
        "id": "aur_alergia_imunidade",
        "categoria": "Auriculoterapia",
        "nome": "Auricular: Rinite, Alergia & Imunidade",
        "padrao_mtc": "Eixo Pulmão/Endócrino/Alergia",
        "indicacao": "Rinite sazonal, congestão nasal, urticária e reforço imunológico complementar",
        "pontos": "Aur-Shenmen, Aur-Pulmão, Aur-Endócrino, Aur-Rim, Aur-Frontal, Aur-Alergia",
        "tecnicas": "sementes ou esferas auriculares",
        "observacoes": "Cautela com Shenmen e Endócrino na gestação; não fazer sangria se anticoagulado.",
    },
    {
        "id": "aur_ombro_joelho",
        "categoria": "Auriculoterapia",
        "nome": "Auricular: Ombro, Joelho & Dor Articular",
        "padrao_mtc": "Triângulo Cibernético + Articulação/Fígado",
        "indicacao": "Manutenção analgésica de bursite, tendinite, gonartrose e rigidez articular",
        "pontos": "Aur-Shenmen, Aur-Rim, Aur-Simpático, Aur-Ombro, Aur-Joelho, Aur-Fígado",
        "tecnicas": "sementes ou esferas (orelha ipsilateral à articulação dolorosa)",
        "observacoes": "Fígado auricular auxilia o relaxamento de tendões e ligamentos.",
    },
]


def _cautela_ponto(token: str) -> bool:
    norm = _norm_upper(token)
    if norm in PONTOS_AURICULARES_GESTACAO:
        return True
    for code in PONTOS_GESTACAO:
        if re.search(rf"(?<![A-Z0-9]){re.escape(code)}(?![0-9])", norm):
            return True
    return False


def _tem_cautela_gestacao(pontos_str: str) -> bool:
    partes = [x.strip() for x in re.split(r"[,;\n]+", pontos_str or "") if x.strip()]
    return any(_cautela_ponto(p) for p in partes)


def pontos_do_protocolo(pontos_str: str) -> list[dict]:
    """Quebra a string de pontos em chips estruturados e clicáveis p/ Base MTC."""
    itens: list[dict] = []
    for raw in re.split(r"[,;\n]+", pontos_str or ""):
        txt = raw.strip()
        if not txt:
            continue
        norm = _norm_upper(txt)
        is_aur = norm.startswith("AUR-") or "AURICUL" in norm
        cautela = _cautela_ponto(txt)
        if is_aur:
            aur_id = AUR_ID_POR_CODIGO.get(norm, "")
            if not aur_id:
                for k, v in AUR_ID_POR_CODIGO.items():
                    if k.replace("AUR-", "") in norm:
                        aur_id = v
                        break
            link = f"/prontuario/base-mtc/?aba=auriculoterapia" + (f"&aur={aur_id}" if aur_id else "")
            itens.append({
                "texto": txt,
                "codigo": txt,
                "is_auricular": True,
                "aur_id": aur_id,
                "cautela_gestacao": cautela,
                "link_base_mtc": link,
            })
        else:
            # Extrai código principal (ex.: "E36 (Zusanli)" -> "E36", "ASHI-LOMBAR" -> "ASHI-LOMBAR")
            m = re.match(r"^(ASHI-[A-Z]+|EX-[A-Z]+[0-9]+|[A-Z]{1,2}[0-9]{1,2})", norm)
            cod = m.group(1) if m else txt
            link = f"/prontuario/base-mtc/?aba=mapas&ponto={cod}"
            itens.append({
                "texto": txt,
                "codigo": cod,
                "is_auricular": False,
                "aur_id": "",
                "cautela_gestacao": cautela,
                "link_base_mtc": link,
            })
    return itens


def classificar_protocolo(pontos_str: str, tecnicas_str: str = "") -> dict:
    """Classifica modalidade técnica sem falsos positivos em observações."""
    chips = pontos_do_protocolo(pontos_str)
    qtd_aur = sum(1 for c in chips if c["is_auricular"])
    qtd_sist = sum(1 for c in chips if not c["is_auricular"])

    if qtd_aur > 0 and qtd_sist == 0:
        tipo = "auriculo"
    elif qtd_aur > 0 and qtd_sist > 0:
        tipo = "misto"
    else:
        tipo = "sistemico"

    tec_norm = _norm_upper(tecnicas_str).lower()
    usa_moxa = ("moxa" in tec_norm) or ("moxabust" in tec_norm)
    somente_moxa = (
        tipo == "sistemico"
        and "moxabust" in tec_norm
        and "agulhamento" not in tec_norm
        and "agulha longa" not in tec_norm
    )
    usa_ventosa = "ventosa" in tec_norm
    usa_agulha = tipo != "auriculo" and not somente_moxa

    if tipo == "auriculo":
        modalidade_label = "Auriculoterapia"
    elif tipo == "misto":
        modalidade_label = "Misto (Sistêmica + Aurículo)"
    elif somente_moxa:
        modalidade_label = "Moxabustão"
    elif usa_moxa and usa_ventosa:
        modalidade_label = "Agulhas + Moxa + Ventosa"
    elif usa_moxa:
        modalidade_label = "Agulhas + Moxa"
    elif usa_ventosa:
        modalidade_label = "Agulhas + Ventosa"
    else:
        modalidade_label = "Agulhas"

    return {
        "tipo": tipo,
        "usa_moxa": usa_moxa,
        "somente_moxa": somente_moxa,
        "usa_ventosa": usa_ventosa,
        "usa_agulha": usa_agulha,
        "modalidade_label": modalidade_label,
    }


PROTOCOLOS_CLASSICOS_MTC: list[dict] = [
    {
        **p,
        **classificar_protocolo(p["pontos"], p.get("tecnicas", "")),
        "cautela_gestacao": _tem_cautela_gestacao(p["pontos"]),
        "pontos_chips": pontos_do_protocolo(p["pontos"]),
    }
    for p in _RAW_PROTOCOLOS
]

PROTOCOLOS_SISTEMICOS_MTC: list[dict] = [
    p for p in PROTOCOLOS_CLASSICOS_MTC if p["tipo"] == "sistemico"
]

PROTOCOLOS_AURICULARES_MTC: list[dict] = [
    p for p in PROTOCOLOS_CLASSICOS_MTC if p["tipo"] == "auriculo"
]


def categorias_classicos() -> list[str]:
    cats = []
    for p in PROTOCOLOS_CLASSICOS_MTC:
        if p["categoria"] not in cats:
            cats.append(p["categoria"])
    return cats


def categorias_resumo() -> list[dict]:
    cont: dict[str, int] = {}
    ordem: list[str] = []
    for p in PROTOCOLOS_CLASSICOS_MTC:
        cat = p["categoria"]
        if cat not in cont:
            cont[cat] = 0
            ordem.append(cat)
        cont[cat] += 1
    return [{"nome": c, "total": cont[c]} for c in ordem]


def categorias_sistemicas_resumo() -> list[dict]:
    cont: dict[str, int] = {}
    ordem: list[str] = []
    for p in PROTOCOLOS_SISTEMICOS_MTC:
        cat = p["categoria"]
        if cat not in cont:
            cont[cat] = 0
            ordem.append(cat)
        cont[cat] += 1
    return [{"nome": c, "total": cont[c]} for c in ordem]


def protocolos_classicos_agrupados() -> list[dict]:
    mapa: dict[str, list[dict]] = {}
    ordem: list[str] = []
    for p in PROTOCOLOS_CLASSICOS_MTC:
        cat = p["categoria"]
        if cat not in mapa:
            mapa[cat] = []
            ordem.append(cat)
        mapa[cat].append(p)
    return [{"categoria": c, "protocolos": mapa[c]} for c in ordem]


def protocolos_sistemicos_agrupados() -> list[dict]:
    mapa: dict[str, list[dict]] = {}
    ordem: list[str] = []
    for p in PROTOCOLOS_SISTEMICOS_MTC:
        cat = p["categoria"]
        if cat not in mapa:
            mapa[cat] = []
            ordem.append(cat)
        mapa[cat].append(p)
    return [{"categoria": c, "protocolos": mapa[c]} for c in ordem]


def protocolos_auriculares() -> list[dict]:
    return list(PROTOCOLOS_AURICULARES_MTC)


def buscar_protocolo_classico(prot_id: str) -> dict | None:
    for p in PROTOCOLOS_CLASSICOS_MTC:
        if p["id"] == prot_id:
            return p
    return None


def protocolos_por_ponto(codigo: str) -> list[dict]:
    """Retorna protocolos clássicos que incluem o código de ponto informado."""
    alvo = _norm_upper(codigo)
    if not alvo:
        return []
    achados = []
    for p in PROTOCOLOS_CLASSICOS_MTC:
        if any(_norm_upper(ch["codigo"]) == alvo for ch in p["pontos_chips"]):
            achados.append({"id": p["id"], "nome": p["nome"], "categoria": p["categoria"]})
    return achados
