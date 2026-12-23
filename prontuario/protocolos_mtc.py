"""Catálogo dos 44 Protocolos Clássicos da Medicina Tradicional Chinesa (MTC).

Todos os códigos de pontos utilizam nomenclatura compatível com
`prontuario/pontos_mtc.py` (para plotagem automática no Mapa Anatômico SVG
da tela de atendimento) e são verificados automaticamente contra as regras
de cautela na gestação (`prontuario/contraindicacoes.py`).
"""

import re

from .contraindicacoes import PONTOS_GESTACAO

_RAW_PROTOCOLOS: list[dict] = [
    # ---------- 1. Emocional, Shen & Sono (6) ----------
    {
        "id": "ansiedade_shen",
        "categoria": "Emocional, Shen & Sono",
        "nome": "Ansiedade & Agitação do Shen",
        "padrao_mtc": "Desarmonia do Coração / Hiperatividade do Shen",
        "indicacao": "Ansiedade generalizada, palpitações, aperto no peito, inquietação mental",
        "pontos": "VG20, EX-HN3, C7, CS6, VC17, Aur-Shenmen",
        "tecnicas": "agulhamento suave, auriculoterapia",
        "observacoes": "Retenção 20–30 min em ambiente silencioso. Respiração diafragmática ao retirar.",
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

    # ---------- 2. Dor & Musculoesquelético (8) ----------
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
        "id": "fibromialgia_dores_difusas",
        "categoria": "Dor & Musculoesquelético",
        "nome": "Fibromialgia & Dores Difusas",
        "padrao_mtc": "Estagnação de Qi do Fígado + Def. de Qi/Xue",
        "indicacao": "Dor muscular difusa, fadiga, sono não reparador, rigidez matinal",
        "pontos": "IG4, F3, VB34, E36, BP6, CS6, VG20, C7",
        "tecnicas": "estímulo muito suave, progressivo",
        "observacoes": "Iniciar com poucos pontos (4–6) para evitar crise de exacerbação inicial.",
    },

    # ---------- 3. Cefaleias, Enxaqueca & Neurologia (5) ----------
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

    # ---------- 5. Digestivo & Metabólico (5) ----------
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
        "pontos": "BP9, E40, E36, BP6, VC12, B20, Aur-Baco",
        "tecnicas": "tonificar Baço e drenar Umidade",
        "observacoes": "Atenção ao uso de BP6 em gestação; avaliar causa clínica se edema assimétrico.",
    },

    # ---------- 6. Saúde da Mulher & Ginecologia (5) ----------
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

    # ---------- 9. Auriculoterapia (4) ----------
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
]


def _tem_cautela_gestacao(pontos_str: str) -> bool:
    upper = (pontos_str or "").upper()
    for code in PONTOS_GESTACAO:
        if re.search(rf"(?<![A-Z0-9]){re.escape(code)}(?![0-9])", upper):
            return True
    return False


PROTOCOLOS_CLASSICOS_MTC: list[dict] = [
    {**p, "cautela_gestacao": _tem_cautela_gestacao(p["pontos"])}
    for p in _RAW_PROTOCOLOS
]


def categorias_classicos() -> list[str]:
    cats = []
    for p in PROTOCOLOS_CLASSICOS_MTC:
        if p["categoria"] not in cats:
            cats.append(p["categoria"])
    return cats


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


def buscar_protocolo_classico(prot_id: str) -> dict | None:
    for p in PROTOCOLOS_CLASSICOS_MTC:
        if p["id"] == prot_id:
            return p
    return None
