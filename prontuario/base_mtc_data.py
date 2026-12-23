"""Base de Conhecimento Técnico de Medicina Tradicional Chinesa (MTC) e Acupuntura.

Centraliza dados estruturados em português para a seção 📖 Base MTC (/prontuario/base-mtc/):
- Catálogo técnico de pontos (mesclado com ATLAS_PONTOS de prontuario/pontos_mtc.py)
- Coordenadas multi-ângulo (Lateral, Cabeça & Face, Mão & Pé)
- Cinco Elementos (Wu Xing) e Pontos Shu Antigos
- Teoria Básica MTC, Relógio Orgânico 24h, Ba Gang, Categorias Especiais e Cun
- Auriculoterapia (34 pontos, zonas anatômicas e 6 protocolos clássicos)
"""

from .pontos_mtc import ATLAS_PONTOS

ELEMENTO_POR_MERIDIANO = {
    "Pulmão (P / LU)": "Metal",
    "Intestino Grosso (IG / LI)": "Metal",
    "Estômago (E / ST)": "Terra",
    "Baço-Pâncreas (BP / SP)": "Terra",
    "Coração (C / HT)": "Fogo",
    "Intestino Delgado (ID / SI)": "Fogo",
    "Bexiga (B / BL)": "Água",
    "Rim (R / KI)": "Água",
    "Pericárdio (CS / PC)": "Fogo",
    "Triplo Aquecedor (TA / SJ)": "Fogo",
    "Vesícula Biliar (VB / GB)": "Madeira",
    "Fígado (F / LR)": "Madeira",
    "Vaso Governador (VG / GV)": "Extra",
    "Vaso Concepção (VC / CV)": "Extra",
    "Extras & Ashi": "Extra",
}

COR_ELEMENTO = {
    "Madeira": "#16a34a",
    "Fogo": "#dc2626",
    "Terra": "#d97706",
    "Metal": "#64748b",
    "Água": "#2563eb",
    "Extra": "#7c3aed",
}

# Fichas técnicas detalhadas dos principais pontos clínicos
FICHAS_PONTOS: dict[str, dict] = {
    # --- VG ---
    "VG20": {
        "categoria": "Reunião dos Yang",
        "localizacao": "No vértex do crânio, na linha média, 5 cun posterior à linha anterior do cabelo (ponto médio entre os ápices das orelhas).",
        "puncao": "Subcutânea/horizontal 0,5–0,8 cun (anterior ou posterior).",
        "acoes": "Eleva o Yang claro, pacifica o Vento interno, acalma o Shen e abre os orifícios sensoriais.",
        "indicacoes": "Cefaleia no vértex, tontura, insônia, depressão, prolapso (moxa), falta de memória, sonolência diurna.",
        "cautelas": "Cautela em hipertensão descontrolada com hiperatividade de Yang do Fígado; evitar punção profunda em fontanelas (lactentes).",
    },
    "VG26": {
        "categoria": "Emergência / Ressuscitação",
        "localizacao": "No filtro labial, na junção do terço superior com os dois terços inferiores entre o nariz e o lábio superior.",
        "puncao": "Oblíqua superior 0,3–0,5 cun.",
        "acoes": "Desperta a consciência, acalma o Shen, desobstrui o Vaso Governador e relaxa a lombar aguda.",
        "indicacoes": "Desmaio/lipotimia, choque, lombalgia aguda com travamento, paralisia facial, rinite.",
        "cautelas": "Técnica sensível/dolorosa — orientar o paciente antes da punção.",
    },
    "VG14": {
        "categoria": "Reunião de todos os Yang",
        "localizacao": "Linha média posterior, depressão abaixo do processo espinhoso de C7.",
        "puncao": "Oblíqua superior 0,5–1,0 cun.",
        "acoes": "Libera o exterior, clarifica Calor, tonifica o Yang Qi e fortalece a imunidade (Wei Qi).",
        "indicacoes": "Febre, resfriado, cervicalgia, rigidez de nuca, asma, fadiga, urticária.",
        "cautelas": "Evitar inserção profunda em direção ao canal medular.",
    },
    "VG4": {
        "categoria": "Porta da Vitalidade",
        "localizacao": "Linha média posterior, depressão abaixo do processo espinhoso de L2 (entre B23 e B23).",
        "puncao": "Perpendicular ou levemente oblíqua superior 0,5–1,0 cun.",
        "acoes": "Aquece e tonifica o Yang do Rim (Mingmen), fortalece a lombar e consolida o Jing.",
        "indicacoes": "Lombalgia crônica por Frio/deficiência, fadiga extrema, extremidades frias, disfunção sexual, diarreia matinal.",
        "cautelas": "Evitar agulhamento profundo; ótima resposta com moxa indireta.",
    },
    # --- VC ---
    "VC17": {
        "categoria": "Mu Frontal do CS / Hui do Qi",
        "localizacao": "Linha média anterior do esterno, no nível do 4º espaço intercostal (entre os mamilos no homem).",
        "puncao": "Horizontal/subcutânea 0,3–0,5 cun.",
        "acoes": "Desbloqueia o Qi do tórax, desce o Qi rebelde do Pulmão/Estômago, acalma o Shen e beneficia as mamas.",
        "indicacoes": "Ansiedade com aperto no peito, falta de ar, asma, tosse, hipogalactia, estagnação emocional.",
        "cautelas": "NUNCA puncionar perpendicularmente (risco de lesão cardíaca/forame esternal congênito).",
    },
    "VC12": {
        "categoria": "Mu Frontal do E / Hui dos Fu",
        "localizacao": "Linha média anterior, 4 cun acima da cicatriz umbilical (ponto médio entre o processo xifoide e o umbigo).",
        "puncao": "Perpendicular 0,8–1,2 cun.",
        "acoes": "Harmoniza o Estômago, tonifica o Baço, transforma Umidade/Mucosidade e alivia dor epigástrica.",
        "indicacoes": "Gastrite, refluxo, náusea, distensão abdominal, digestão lenta, fadiga pós-prandial.",
        "cautelas": "Superficial em pacientes magros ou após refeição volumosa.",
    },
    "VC6": {
        "categoria": "Mar do Qi (Qihai)",
        "localizacao": "Linha média anterior, 1,5 cun abaixo da cicatriz umbilical.",
        "puncao": "Perpendicular 0,8–1,5 cun.",
        "acoes": "Tonifica intensamente o Qi e o Yang original, regula a menstruação e consolida o Aquecedor Inferior.",
        "indicacoes": "Fadiga crônica, fraqueza, distensão abdominal, constipação por deficiência, dismenorreia, diarreia crônica.",
        "cautelas": "Cautela na gestação (abdome inferior). Verificar esvaziamento vesical antes da punção profunda.",
    },
    "VC4": {
        "categoria": "Mu Frontal do ID",
        "localizacao": "Linha média anterior, 3 cun abaixo da cicatriz umbilical.",
        "puncao": "Perpendicular 0,8–1,2 cun.",
        "acoes": "Nutre Yuan Qi, Yin, Yang e Jing do Rim; regula o útero e fortalece a bexiga.",
        "indicacoes": "Infertilidade, irregularidade menstrual, lombalgia crônica, incontinência urinária, astenia, friorento.",
        "cautelas": "CONTRAINDICADO na gestação (abdome inferior). Bexiga deve estar vazia.",
    },
    "VC3": {
        "categoria": "Mu Frontal da Bexiga",
        "localizacao": "Linha média anterior, 4 cun abaixo do umbigo (1 cun acima da borda superior da sínfise púbica).",
        "puncao": "Perpendicular 0,5–1,0 cun.",
        "acoes": "Regula a Bexiga, drena Umidade-Calor do Aquecedor Inferior e fortalece o Rim.",
        "indicacoes": "Cistite, retenção/incontinência urinária, dismenorreia, corrimento vaginal.",
        "cautelas": "CONTRAINDICADO na gestação. Bexiga deve estar vazia.",
    },
    # --- Extras ---
    "EX-HN3": {
        "categoria": "Extra (Cabeça/Face)",
        "localizacao": "Linha média frontal, exatamente entre as sobrancelhas (glabela).",
        "puncao": "Pinçar a pele e inserir horizontal inferior 0,3–0,5 cun.",
        "acoes": "Acalma profundamente o Shen, dissipa Vento frontal e desobstrui o nariz.",
        "indicacoes": "Insônia, ansiedade, cefaleia frontal, sinusite, rinite, tensão ocular.",
        "cautelas": "Evitar inserção perpendicular; baixo risco se feita com pinçamento da pele.",
    },
    "EX-HN5": {
        "categoria": "Extra (Têmpora)",
        "localizacao": "Na depressão da têmpora, cerca de 1 cun posterior ao ponto médio entre a ponta da sobrancelha e o canto externo do olho.",
        "puncao": "Perpendicular 0,3–0,5 cun ou oblíqua posterior 0,5–0,8 cun.",
        "acoes": "Extingue Vento, clarifica Calor, alivia dor temporal e beneficia os olhos.",
        "indicacoes": "Enxaqueca, cefaleia temporal, neuralgia do trigêmeo, dor/fadiga ocular, paralisia facial.",
        "cautelas": "Cautela com a artéria temporal superficial.",
    },
    "EX-HN1": {
        "categoria": "Extra (4 pontos ao redor de VG20)",
        "localizacao": "Grupo de 4 pontos localizados a 1 cun anterior, posterior, esquerdo e direito de VG20.",
        "puncao": "Subcutânea 0,5–0,8 cun em direção a VG20.",
        "acoes": "Acalma a mente, clareia o intelecto e potencializa VG20.",
        "indicacoes": "Insônia, ansiedade, déficit de atenção/memória, vertigem, cefaleia no vértex.",
        "cautelas": "Evitar áreas de lesão do couro cabeludo.",
    },
    "EX-B2": {
        "categoria": "Extra (Huatuo Jiaji)",
        "localizacao": "Bilaterais, 0,5 cun lateral à borda inferior dos processos espinhosos de T1 a L5.",
        "puncao": "Perpendicular/oblíqua medial 0,5–1,0 cun (torácica mais superficial).",
        "acoes": "Regula os meridianos Du e Bexiga, desbloqueia Qi/Xue paravertebral e harmoniza órgãos internos.",
        "indicacoes": "Dores cervicais/torácicas/lombares, hérnia de disco, herpes zóster, ciatalgia.",
        "cautelas": "Na região torácica, NUNCA dirigir obliquamente para lateral/profundo (risco de pneumotórax).",
    },
    # --- P ---
    "P1": {
        "categoria": "Mu Frontal do Pulmão",
        "localizacao": "Parede anterior do tórax, 6 cun lateral à linha média, no 1º espaço intercostal (1 cun abaixo da fossa infraclavicular).",
        "puncao": "Oblíqua lateral 0,5–0,8 cun (afastando-se do pulmão).",
        "acoes": "Dispersa e descende o Qi do Pulmão, transforma Mucosidade e alivia plenitude torácica.",
        "indicacoes": "Tosse, asma, bronquite, dor no peito/ombro anterior, opressão emocional.",
        "cautelas": "RISCO DE PNEUMOTÓRAX se puncionado profundamente ou medialmente.",
    },
    "P7": {
        "categoria": "Luo / Confluência Ren Mai",
        "localizacao": "Margem radial do antebraço, 1,5 cun proximal à prega do punho, acima do processo estiloide do rádio.",
        "puncao": "Oblíqua proximal 0,3–0,5 cun.",
        "acoes": "Libera o exterior, desobstrui o nariz, descende o Qi do Pulmão e regula o Vaso Concepção.",
        "indicacoes": "Resfriado inicial, dor de garganta, rinite, tosse, rigidez de nuca, cefaleia occipital, tristeza retida.",
        "cautelas": "Punção superficial — próxima à veia cefálica e nervo radial superficial.",
    },
    "P9": {
        "categoria": "Yuan-Fonte / Hui dos Vasos",
        "localizacao": "Prega anterior do punho, no lado radial da artéria radial.",
        "puncao": "Perpendicular 0,2–0,3 cun.",
        "acoes": "Tonifica o Qi e o Yin do Pulmão, resolve Mucosidade e promove a circulação sanguínea.",
        "indicacoes": "Asma crônica, tosse crônica, voz fraca, dor no punho, má circulação periférica.",
        "cautelas": "Evitar a artéria radial ao inserir a agulha.",
    },
    # --- IG ---
    "IG4": {
        "categoria": "Yuan-Fonte (Quatro Portões)",
        "localizacao": "Dorso da mão, entre o 1º e o 2º metacarpos, no ponto médio do 2º metacarpo (ápice da proeminência muscular).",
        "puncao": "Perpendicular 0,5–1,0 cun.",
        "acoes": "Libera o exterior, expele Vento, move intensamente Qi e Xue, excelente analgésico (face/cabeça/corpo).",
        "indicacoes": "Cefaleia, dor dental, rinite/sinusite, dor muscular geral, febre, constipação, paralisia facial.",
        "cautelas": "CONTRAINDICADO na gestação (ação descendente/ocitócica forte).",
    },
    "IG11": {
        "categoria": "He-Mar",
        "localizacao": "Extremidade lateral da prega cubital do cotovelo flexionado (entre o fim da prega e o epicôndilo lateral).",
        "puncao": "Perpendicular 0,8–1,2 cun.",
        "acoes": "Clarifica Calor e Calor no Sangue, drena Umidade, alivia prurido e beneficia o cotovelo.",
        "indicacoes": "Febre, hipertensão, eczema/urticária/alergias de pele, epicondilite lateral, dor no ombro/braço.",
        "cautelas": "Seguro; posicionar o cotovelo flexionado para facilitar a localização.",
    },
    "IG15": {
        "categoria": "Local Ombro",
        "localizacao": "Na depressão anterior e inferior ao acrômio quando o braço é abduzido a 90°.",
        "puncao": "Perpendicular/oblíqua inferior 0,8–1,2 cun.",
        "acoes": "Desobstrui o meridiano no ombro, expele Vento-Umidade e beneficia as articulações.",
        "indicacoes": "Bursite, tendinite do supraespinhal, capsulite adesiva (ombro congelado), hemiplegia.",
        "cautelas": "Evitar inserção excessivamente medial.",
    },
    "IG20": {
        "categoria": "Local Face/Nariz",
        "localizacao": "No sulco nasolabial, ao nível do ponto médio da borda lateral da asa do nariz.",
        "puncao": "Oblíqua medial/superior 0,3–0,5 cun.",
        "acoes": "Abre as passagens nasais, dispersa Vento e clarifica Calor na face.",
        "indicacoes": "Congestão nasal, rinite alérgica, sinusite, anosmia, paralisia facial.",
        "cautelas": "Inserção suave; área muito vascularizada e sensível.",
    },
    # --- E ---
    "E25": {
        "categoria": "Mu Frontal do IG",
        "localizacao": "Abdome, 2 cun lateral ao centro da cicatriz umbilical.",
        "puncao": "Perpendicular 0,8–1,2 cun.",
        "acoes": "Regula os intestinos, transforma Umidade e promove o trânsito de Qi no Aquecedor Médio/Inferior.",
        "indicacoes": "Constipação, diarreia, síndrome do intestino irritável, distensão abdominal, dismenorreia.",
        "cautelas": "Cautela na gestação avançada.",
    },
    "E36": {
        "categoria": "He-Mar / Ponto de Comando Abdominal",
        "localizacao": "Face anterolateral da perna, 3 cun abaixo de E35 (borda inferior da patela), 1 dedo lateral à crista tibial anterior.",
        "puncao": "Perpendicular 1,0–1,5 cun.",
        "acoes": "Grande tonificador de Qi e Xue, harmoniza Estômago/Baço, fortalece Wei Qi (imunidade) e acalma o Shen.",
        "indicacoes": "Fadiga, baixa imunidade, gastrite, distensão, fraqueza nos membros inferiores, recuperação geral, prevenção em saúde.",
        "cautelas": "Ponto mais versátil e seguro da acupuntura. Excelente com moxa para longevidade.",
    },
    "E40": {
        "categoria": "Luo-Conexão (Mucosidade)",
        "localizacao": "Face anterolateral da perna, 8 cun abaixo da prega do joelho (ponto médio entre joelho e maléolo lateral), 2 dedos lateral à crista tibial.",
        "puncao": "Perpendicular 1,0–1,5 cun.",
        "acoes": "Principal ponto para transformar Mucosidade (Fleuma) visível e invisível em qualquer parte do corpo.",
        "indicacoes": "Tosse com catarro, tontura/vertigem, sensação de peso na cabeça, dislipidemia, náusea, opressão torácica, ansiedade com névoa mental.",
        "cautelas": "Seguro e de fácil acesso.",
    },
    "E44": {
        "categoria": "Ying-Manancial",
        "localizacao": "Dorso do pé, proximal à comissura interdigital entre o 2º e o 3º dedos.",
        "puncao": "Perpendicular 0,3–0,5 cun.",
        "acoes": "Clarifica Calor e Fogo do Estômago, harmoniza os intestinos e alivia dor na face.",
        "indicacoes": "Dor de dente inferior, aftas, gengivite, azia/queimação, cefaleia frontal, constipação por Calor.",
        "cautelas": "Região sensível do dorso do pé.",
    },
    # --- BP ---
    "BP4": {
        "categoria": "Luo / Confluência Chong Mai",
        "localizacao": "Margem medial do pé, na depressão anterior e inferior à base do 1º metatarso.",
        "puncao": "Perpendicular 0,5–0,8 cun.",
        "acoes": "Fortalece Baço/Estômago, regula o Chong Mai e acalma o Shen.",
        "indicacoes": "Gastralgia, náusea, diarreia, dismenorreia, ansiedade (excelente em par com CS6).",
        "cautelas": "Inserção firme pode ser sensível na borda plantar.",
    },
    "BP6": {
        "categoria": "Reunião dos 3 Yin da Perna",
        "localizacao": "Face medial da perna, 3 cun acima da proeminência do maléolo medial, junto à borda posterior da tíbia.",
        "puncao": "Perpendicular 1,0–1,5 cun.",
        "acoes": "Tonifica Baço/Estômago, nutre Xue e Yin (Rim/Fígado), transforma Umidade e acalma o Shen.",
        "indicacoes": "Insônia, ansiedade, TPM, dismenorreia, menopausa, edema, digestão fraca, fadiga crônica.",
        "cautelas": "CONTRAINDICADO na gestação (pode induzir contrações uterinas).",
    },
    "BP9": {
        "categoria": "He-Mar",
        "localizacao": "Face medial da perna, na depressão abaixo e posterior ao côndilo medial da tíbia.",
        "puncao": "Perpendicular 1,0–1,5 cun.",
        "acoes": "Principal ponto para drenar Umidade e Umidade-Calor do corpo (especialmente Aquecedor Inferior).",
        "indicacoes": "Edema nas pernas, retenção de líquido, dor no joelho medial, cistite, peso corporal/pernas pesadas, diarreia.",
        "cautelas": "Seguro; evite puncionar diretamente a veia safena magna.",
    },
    "BP10": {
        "categoria": "Mar do Sangue (Xuehai)",
        "localizacao": "Face medial da coxa, 2 cun acima da borda superior medial da patela, na saliência do músculo vasto medial.",
        "puncao": "Perpendicular 1,0–1,2 cun.",
        "acoes": "Move, refresca e nutre o Xue (Sangue); alivia estagnação e Calor no Sangue.",
        "indicacoes": "Eczema/urticária com prurido, dismenorreia com coágulos, dor no joelho medial, anemia/deficiência de Xue.",
        "cautelas": "Seguro.",
    },
    # --- C ---
    "C7": {
        "categoria": "Yuan-Fonte / Shu-Riacho",
        "localizacao": "Prega anterior do punho, no lado radial do tendão flexor ulnar do carpo (proximal ao osso pisiforme).",
        "puncao": "Perpendicular 0,3–0,5 cun.",
        "acoes": "Nutre o Xue do Coração, acalma profundamente o Shen (mente/espírito) e harmoniza as emoções.",
        "indicacoes": "Insônia, ansiedade, palpitações, estresse, tristeza, irritabilidade, déficit de memória.",
        "cautelas": "Evitar a artéria ulnar (imediatamente radial ao tendão).",
    },
    # --- ID ---
    "ID3": {
        "categoria": "Shu / Confluência Du Mai",
        "localizacao": "Margem ulnar da mão, com o punho cerrado, na depressão proximal à cabeça do 5º metacarpo.",
        "puncao": "Perpendicular 0,5–0,8 cun.",
        "acoes": "Abre e relaxa o Vaso Governador (Du Mai), alivia dor/rigidez da coluna inteira e clarifica o Shen.",
        "indicacoes": "Torcicolo, cervicalgia, lombalgia aguda, dorsalgia, cefaleia occipital, zumbido, dormência ulnar.",
        "cautelas": "Seguro; clássico em par com B62 para coluna.",
    },
    "ID11": {
        "categoria": "Local Escápula",
        "localizacao": "Na fossa infraespinhal, junção do terço superior com os dois terços inferiores da escápula (ponto doloroso central).",
        "puncao": "Perpendicular ou oblíqua 0,5–1,0 cun.",
        "acoes": "Desbloqueia escápula e ombro, move Qi no tórax e alivia dor irradiada para o braço.",
        "indicacoes": "Escapulalgia, bursite/tendinite de ombro, dor miofascial dorsal, opressão mamária/torácica.",
        "cautelas": "Seguro desde que respeitado o plano ósseo da escápula.",
    },
    # --- B ---
    "B2": {
        "categoria": "Local Face/Olhos",
        "localizacao": "Na extremidade medial da sobrancelha, incisura supraorbital.",
        "puncao": "Subcutânea inferior/lateral 0,3–0,5 cun.",
        "acoes": "Extingue Vento, alivia dor frontal/ocular e melhora a visão.",
        "indicacoes": "Cefaleia frontal/retro-orbital, sinusite, conjuntivite, tiques palpebrais, vista cansada.",
        "cautelas": "Não puncionar profundamente em direção à órbita ocular.",
    },
    "B10": {
        "categoria": "Janela do Céu",
        "localizacao": "Nuca, 1,3 cun lateral à linha média (borda lateral do trapézio), na linha posterior do cabelo.",
        "puncao": "Perpendicular 0,5–0,8 cun.",
        "acoes": "Libera a nuca, expele Vento, clareia a mente e beneficia olhos e pescoço.",
        "indicacoes": "Cervicalgia, rigidez de nuca, cefaleia occipital, tontura, congestão nasal.",
        "cautelas": "Evitar inserção profunda medial/superior em direção ao tronco encefálico.",
    },
    "B13": {
        "categoria": "Shu Dorsal do Pulmão",
        "localizacao": "Costas, 1,5 cun lateral à linha média posterior, no nível abaixo do processo espinhoso de T3.",
        "puncao": "Oblíqua medial/inferior 0,5–0,8 cun.",
        "acoes": "Tonifica o Qi e o Yin do Pulmão, libera o exterior e alivia tosse/asma.",
        "indicacoes": "Asma, bronquite, rinite crônica, tosse, baixa imunidade, sudorese espontânea.",
        "cautelas": "RISCO DE PNEUMOTÓRAX se puncionado perpendicular/profundo.",
    },
    "B18": {
        "categoria": "Shu Dorsal do Fígado",
        "localizacao": "Costas, 1,5 cun lateral à linha média posterior, abaixo de T9.",
        "puncao": "Oblíqua medial/inferior 0,5–0,8 cun.",
        "acoes": "Harmoniza e nutre o Fígado e o Xue, desbloqueia o Qi estagnado e beneficia os olhos/tendões.",
        "indicacoes": "Estresse, irritabilidade, enxaqueca, olho seco, tendinite crônica, TPM, insônia.",
        "cautelas": "RISCO DE PNEUMOTÓRAX se puncionado perpendicular/profundo.",
    },
    "B20": {
        "categoria": "Shu Dorsal do Baço",
        "localizacao": "Costas, 1,5 cun lateral à linha média posterior, abaixo de T11.",
        "puncao": "Oblíqua medial/inferior 0,5–0,8 cun.",
        "acoes": "Tonifica o Baço, gera Qi e Xue, transforma Umidade e eleva o Qi.",
        "indicacoes": "Fadiga, distensão abdominal, digestão lenta, edema, diarreia crônica, preocupação excessiva.",
        "cautelas": "RISCO DE PNEUMOTÓRAX em punção torácica profunda.",
    },
    "B23": {
        "categoria": "Shu Dorsal do Rim",
        "localizacao": "Região lombar, 1,5 cun lateral à linha média posterior, abaixo do processo espinhoso de L2.",
        "puncao": "Perpendicular 0,8–1,2 cun.",
        "acoes": "Tonifica o Rim (Yin, Yang e Jing), fortalece a lombar, os ossos e beneficia audição/fertilidade.",
        "indicacoes": "Lombalgia crônica, fadiga, zumbido, queda de cabelo, osteoporose, infertilidade, noctúria.",
        "cautelas": "Evitar punção muito profunda em pacientes magros (loja renal).",
    },
    "B25": {
        "categoria": "Shu Dorsal do IG",
        "localizacao": "Região lombar, 1,5 cun lateral à linha média posterior, abaixo de L4 (nível da crista ilíaca).",
        "puncao": "Perpendicular 0,8–1,2 cun.",
        "acoes": "Alivia dor lombar baixa e regula os intestinos.",
        "indicacoes": "Lombalgia L4-L5, ciatalgia, constipação, diarreia, síndrome do intestino irritável.",
        "cautelas": "Em gestantes, se usado, manter inserção bem superficial e sem manipulação forte.",
    },
    "B40": {
        "categoria": "He-Mar / Comando Lombar",
        "localizacao": "Centro exato da fossa poplítea (atrás do joelho), entre os tendões do bíceps femoral e semitendíneo.",
        "puncao": "Perpendicular 0,8–1,2 cun (cuidado com vasos poplíteos).",
        "acoes": "Principal ponto distal para lombalgia aguda/crônica; refresca o Sangue e relaxa tendões.",
        "indicacoes": "Lombalgia, ciatalgia, dor no joelho posterior, calor/urticária aguda.",
        "cautelas": "Evitar punção profunda brusca (artéria e nervo poplíteo). Não usar eletro forte.",
    },
    "B52": {
        "categoria": "Reforço Lombar / Rim",
        "localizacao": "Região lombar, 3 cun lateral à linha média posterior, abaixo de L2 (mesmo nível de B23 e VG4).",
        "puncao": "Perpendicular 0,5–0,8 cun.",
        "acoes": "Fortalece o Rim, a lombar e a força de vontade (Zhi).",
        "indicacoes": "Lombalgia lateral crônica, apatia, falta de motivação, fadiga, alterações urinárias.",
        "cautelas": "Cautela com profundidade (rim subjacente).",
    },
    "B60": {
        "categoria": "Jing-Rio (Aspirina da MTC)",
        "localizacao": "Face lateral do tornozelo, na depressão entre o maléolo lateral e o tendão calcâneo (Aquiles).",
        "puncao": "Perpendicular 0,5–0,8 cun.",
        "acoes": "Desobstrui todo o canal da Bexiga, excelente analgésico para coluna/cervical/lombar e tendões.",
        "indicacoes": "Lombalgia, ciatalgia, dor cervical, cefaleia occipital, tendinite de Aquiles.",
        "cautelas": "CONTRAINDICADO na gestação (pode facilitar trabalho de parto).",
    },
    "B62": {
        "categoria": "Confluência Yang Qiao Mai",
        "localizacao": "Depressão diretamente abaixo da borda inferior do maléolo lateral.",
        "puncao": "Perpendicular 0,3–0,5 cun.",
        "acoes": "Abre Yang Qiao Mai, relaxa os tendões laterais, acalma o Shen e trata insônia/coluna.",
        "indicacoes": "Insônia (excesso de Yang), cefaleia occipital, lombalgia irradiada, rigidez cervical (par com ID3).",
        "cautelas": "Seguro.",
    },
    # --- R ---
    "R1": {
        "categoria": "Jing-Poço",
        "localizacao": "Planta do pé, na depressão formada com flexão dos dedos, entre o 2º e 3º metatarsos (terço anterior).",
        "puncao": "Perpendicular 0,3–0,5 cun (ou massagem/semente).",
        "acoes": "Enraíza e desce o Yang/Fogo em excesso na cabeça, nutre o Yin do Rim e acalma o Shen.",
        "indicacoes": "Insônia rebelde, hipertensão aguda, ondas de calor, cefaleia no vértex, desmaio, ansiedade agitada.",
        "cautelas": "Ponto bastante doloroso na punção; frequentemente preferem-se sementes, emplastros ou pressão.",
    },
    "R3": {
        "categoria": "Yuan-Fonte / Shu-Riacho",
        "localizacao": "Face medial do tornozelo, depressão entre a proeminência do maléolo medial e o tendão calcâneo.",
        "puncao": "Perpendicular 0,5–0,8 cun.",
        "acoes": "Nutre Yin, Yang e Essência (Jing) do Rim; fortalece a lombar e ancora o Qi do Pulmão.",
        "indicacoes": "Lombalgia crônica, cansaço, zumbido, insônia, menopausa, asma crônica, pés frios ou quentes.",
        "cautelas": "Seguro; atenção leve à artéria tibial posterior.",
    },
    "R6": {
        "categoria": "Confluência Yin Qiao Mai",
        "localizacao": "Depressão 1 cun diretamente abaixo do maléolo medial.",
        "puncao": "Perpendicular 0,3–0,5 cun.",
        "acoes": "Nutre profundamente o Yin, umedece a garganta, acalma a mente e beneficia o sono.",
        "indicacoes": "Insônia (dificuldade em manter o sono), garganta seca, fogachos, constipação por secura, olhos secos.",
        "cautelas": "Seguro (par clássico com P7).",
    },
    # --- CS ---
    "CS6": {
        "categoria": "Luo / Confluência Yin Wei Mai",
        "localizacao": "Face anterior do antebraço, 2 cun acima da prega do punho, entre os tendões palmar longo e flexor radial do carpo.",
        "puncao": "Perpendicular 0,5–1,0 cun.",
        "acoes": "Abre e relaxa o tórax, acalma o Shen, harmoniza o Estômago e regula o ritmo cardíaco.",
        "indicacoes": "Ansiedade, insônia, náusea/enjoo (inclusive gestação), palpitações, aperto no peito, síndrome do túnel do carpo.",
        "cautelas": "Evitar atingir diretamente o nervo mediano (choque elétrico agudo).",
    },
    # --- TA ---
    "TA5": {
        "categoria": "Luo / Confluência Yang Wei Mai",
        "localizacao": "Dorso do antebraço, 2 cun acima da prega dorsal do punho, entre rádio e ulna.",
        "puncao": "Perpendicular 0,5–1,0 cun.",
        "acoes": "Libera o exterior (Vento-Calor), desbloqueia o Shaoyang (laterais do corpo), beneficia ouvidos e punho.",
        "indicacoes": "Enxaqueca temporal, dor lateral no pescoço/ombro, resfriado com febre, zumbido, dor de ouvido, par com VB41.",
        "cautelas": "Seguro.",
    },
    "TA17": {
        "categoria": "Local Ouvido/Face",
        "localizacao": "Atrás do lóbulo da orelha, na depressão entre o processo mastoide e o ramo da mandíbula.",
        "puncao": "Perpendicular/oblíqua 0,5–0,8 cun.",
        "acoes": "Expele Vento local, desobstrui o ouvido e alivia dor da ATM.",
        "indicacoes": "Zumbido, otalgia, paralisia facial periférica, disfunção da ATM, torcicolo.",
        "cautelas": "Cautela com o nervo facial e ramos vasculares parotídeos.",
    },
    # --- VB ---
    "VB20": {
        "categoria": "Vento / Cabeça & Nuca",
        "localizacao": "Nuca, abaixo do osso occipital, na depressão entre as origens dos músculos esternocleidomastoideo e trapézio.",
        "puncao": "Oblíqua em direção à ponta do nariz ou olho oposto, 0,5–0,8 cun.",
        "acoes": "Expulsa Vento externo e interno, alivia rigidez cervical, beneficia olhos/ouvidos e acalma o Yang do Fígado.",
        "indicacoes": "Enxaqueca, cefaleia occipital, tontura, torcicolo, resfriado, zumbido, tensão ocular.",
        "cautelas": "NUNCA dirigir profundamente para cima/medial em direção ao forame magno.",
    },
    "VB21": {
        "categoria": "Local Ombro/Trapézio",
        "localizacao": "No topo do ombro (trapézio superior), ponto médio entre o processo espinhoso de C7 e o acrômio.",
        "puncao": "Perpendicular/oblíqua posterior 0,5–0,8 cun (sempre superficial).",
        "acoes": "Relaxa fortemente o trapézio/ombro, desce o Qi rebelde e libera estagnação.",
        "indicacoes": "Tensão cervical e de ombros, cefaleia tensional, mastite, rigidez de nuca.",
        "cautelas": "CONTRAINDICADO na gestação + RISCO DE PNEUMOTÓRAX (ápice pulmonar logo abaixo!).",
    },
    "VB30": {
        "categoria": "Local Quadril/Ciático",
        "localizacao": "Região glútea lateral, junção do terço lateral com os dois terços mediais entre o trocanter maior do fêmur e o hiato sacral.",
        "puncao": "Perpendicular profunda 1,5–2,5 cun (agulha longa).",
        "acoes": "Desobstrui profundamente o meridiano no quadril e perna; ponto soberano da ciatalgia.",
        "indicacoes": "Ciatalgia, lombociatalgia, dor no quadril/glúteo, bursite trocantérica, fraqueza na perna.",
        "cautelas": "Evitar estimulação excessiva se atingir diretamente o nervo ciático.",
    },
    "VB34": {
        "categoria": "He-Mar / Hui dos Tendões",
        "localizacao": "Face lateral da perna, na depressão anterior e inferior à cabeça da fíbula.",
        "puncao": "Perpendicular 1,0–1,5 cun.",
        "acoes": "Ponto influente de todos os tendões/músculos; circula Qi do Fígado/VB e beneficia joelhos e hipocôndrio.",
        "indicacoes": "Tendinites, cãibras, contraturas musculares, dor no joelho, ciatalgia lateral, dor nos hipocôndrios.",
        "cautelas": "Atenção ao nervo fibular comum (lateral/posterior à cabeça da fíbula).",
    },
    "VB39": {
        "categoria": "Hui da Medula",
        "localizacao": "Face lateral da perna, 3 cun acima da proeminência do maléolo lateral, borda anterior da fíbula.",
        "puncao": "Perpendicular 0,8–1,2 cun.",
        "acoes": "Nutre a Medula e os ossos, fortalece a lombar e relaxa a região cervical.",
        "indicacoes": "Torcicolo (excelente ponto distal), fraqueza óssea, osteoporose, anemia, ciatalgia.",
        "cautelas": "Seguro.",
    },
    "VB41": {
        "categoria": "Shu / Confluência Dai Mai",
        "localizacao": "Dorso do pé, na depressão proximal à junção do 4º e 5º metatarsos (lateral ao tendão extensor do 5º dedo).",
        "puncao": "Perpendicular 0,3–0,5 cun.",
        "acoes": "Desbloqueia o Shaoyang e o Vaso Cintura (Dai Mai), alivia dor lateral da cabeça, peito e costelas.",
        "indicacoes": "Enxaqueca lateral/temporal (par com TA5), otite, dor nos hipocôndrios, distensão mamária/TPM.",
        "cautelas": "Seguro.",
    },
    # --- F ---
    "F3": {
        "categoria": "Yuan-Fonte / Quatro Portões",
        "localizacao": "Dorso do pé, na depressão proximal à junção do 1º e 2º metatarsos.",
        "puncao": "Perpendicular 0,5–0,8 cun.",
        "acoes": "Move intensamente o Qi do Fígado, pacifica o Yang/Vento interno, nutre o Xue e alivia espasmos.",
        "indicacoes": "Estresse, irritabilidade, enxaqueca, TPM, hipertensão, insônia, cãibras, olhos vermelhos (clássico em par com IG4).",
        "cautelas": "Cautela em pacientes muito debilitados ou gestantes (preferir sedação suave/evitar se risco).",
    },
    "F8": {
        "categoria": "He-Mar (Mãe / Tonificação)",
        "localizacao": "Com o joelho flexionado, na extremidade medial da prega poplítea, depressão anterior aos tendões musculares.",
        "puncao": "Perpendicular 0,8–1,2 cun.",
        "acoes": "Nutre o Xue e o Yin do Fígado, drena Umidade-Calor do Aquecedor Inferior e relaxa o joelho.",
        "indicacoes": "Deficiência de Xue do Fígado, olhos secos, tontura, dor medial do joelho, irregularidade menstrual.",
        "cautelas": "Seguro.",
    },
}


def _categoria_padrao(codigo: str) -> str:
    if codigo.startswith("VG"):
        return "Vaso Governador"
    if codigo.startswith("VC"):
        return "Vaso Concepção"
    if codigo.startswith("EX-") or codigo.startswith("ASHI"):
        return "Extra / Ashi"
    return "Ponto do Meridiano"


def _puncao_padrao(vista: str, codigo: str) -> str:
    if codigo.startswith("B1") and len(codigo) == 3:
        return "Oblíqua 0,5–0,8 cun (evitar pneumotórax)."
    if vista == "posterior":
        return "Perpendicular ou oblíqua 0,5–1,0 cun conforme região anatômica."
    return "Perpendicular ou oblíqua 0,3–1,0 cun conforme espessura muscular."


def construir_catalogo_tecnico() -> list[dict]:
    """Enriquece todos os pontos corporais e extras de ATLAS_PONTOS com ficha técnica."""
    itens = []
    for p in ATLAS_PONTOS:
        if p["vista"] == "auricular":
            continue
        cod = p["codigo"]
        ficha = FICHAS_PONTOS.get(cod, {})
        elemento = ELEMENTO_POR_MERIDIANO.get(p["meridiano"], "Extra")
        cautela_base = ficha.get("cautelas") or (
            "CONTRAINDICADO / alta cautela na gestação."
            if p.get("cautela_gestacao")
            else "Respeitar anatomia local, assepsia e sensibilidade do paciente."
        )
        if p.get("cautela_gestacao") and "gestaç" not in cautela_base.lower():
            cautela_base = "Cautela na gestação. " + cautela_base
        itens.append({
            "codigo": cod,
            "intl": p["intl"],
            "aliases": p["aliases"],
            "nome": p["nome"],
            "meridiano": p["meridiano"],
            "elemento": elemento,
            "cor": COR_ELEMENTO.get(elemento, "#475569"),
            "vista": p["vista"],
            "x": p["x"],
            "y": p["y"],
            "bilateral": p["bilateral"],
            "cautela_gestacao": p["cautela_gestacao"],
            "categoria": ficha.get("categoria") or _categoria_padrao(cod),
            "localizacao": ficha.get("localizacao") or f"Trajeto do canal {p['meridiano']} — vista {p['vista']}. Consulte referências proporcionais em cun.",
            "puncao": ficha.get("puncao") or _puncao_padrao(p["vista"], cod),
            "acoes": ficha.get("acoes") or f"Regula e desobstrui o Qi/Xue no canal {p['meridiano']}.",
            "indicacoes": ficha.get("indicacoes") or f"Condições locais e sistêmicas relacionadas ao meridiano {p['meridiano']}.",
            "cautelas": cautela_base,
            "tem_ficha_completa": cod in FICHAS_PONTOS,
        })
    return itens


# ---------- Coordenadas para mapas adicionais (Multi-ângulo) ----------
# Perfil Lateral direito do corpo (viewBox="0 0 240 470")
MAPA_LATERAL_PONTOS = [
    {"codigo": "VG20", "x": 116, "y": 17},
    {"codigo": "EX-HN5", "x": 134, "y": 41},
    {"codigo": "VB14", "x": 144, "y": 33},
    {"codigo": "E8", "x": 132, "y": 28},
    {"codigo": "ID19", "x": 122, "y": 48},
    {"codigo": "TA17", "x": 114, "y": 54},
    {"codigo": "VB20", "x": 100, "y": 60},
    {"codigo": "VB21", "x": 114, "y": 86},
    {"codigo": "IG15", "x": 122, "y": 104},
    {"codigo": "TA14", "x": 110, "y": 108},
    {"codigo": "IG11", "x": 118, "y": 168},
    {"codigo": "TA5", "x": 120, "y": 210},
    {"codigo": "IG4", "x": 132, "y": 240},
    {"codigo": "VB26", "x": 124, "y": 202},
    {"codigo": "VB30", "x": 108, "y": 248},
    {"codigo": "VB31", "x": 118, "y": 286},
    {"codigo": "VB34", "x": 124, "y": 348},
    {"codigo": "E36", "x": 134, "y": 356},
    {"codigo": "VB39", "x": 122, "y": 406},
    {"codigo": "B60", "x": 104, "y": 424},
    {"codigo": "VB40", "x": 122, "y": 428},
    {"codigo": "B62", "x": 114, "y": 436},
    {"codigo": "VB41", "x": 136, "y": 442},
]

# Zoom Cabeça & Face: Frontal (x: 0..180) + Perfil (x: 180..360), viewBox="0 0 360 240"
MAPA_CABECA_PONTOS = [
    # Frontal (centro x=90)
    {"codigo": "VG20", "x": 90, "y": 26},
    {"codigo": "EX-HN1", "x": 70, "y": 33},
    {"codigo": "VG24", "x": 90, "y": 48},
    {"codigo": "VB14", "x": 66, "y": 66},
    {"codigo": "E8", "x": 52, "y": 54},
    {"codigo": "B2", "x": 74, "y": 82},
    {"codigo": "EX-HN3", "x": 90, "y": 86},
    {"codigo": "TA23", "x": 48, "y": 88},
    {"codigo": "EX-HN5", "x": 38, "y": 104},
    {"codigo": "E2", "x": 68, "y": 114},
    {"codigo": "IG20", "x": 76, "y": 138},
    {"codigo": "VG26", "x": 90, "y": 152},
    {"codigo": "E4", "x": 70, "y": 164},
    {"codigo": "E6", "x": 138, "y": 162},
    {"codigo": "E7", "x": 144, "y": 124},
    # Perfil direito (centro x=265)
    {"codigo": "VG20", "x": 260, "y": 28, "sub": "perfil"},
    {"codigo": "EX-HN5", "x": 302, "y": 102, "sub": "perfil"},
    {"codigo": "ID19", "x": 258, "y": 118, "sub": "perfil"},
    {"codigo": "TA17", "x": 244, "y": 138, "sub": "perfil"},
    {"codigo": "VG16", "x": 208, "y": 142, "sub": "perfil"},
    {"codigo": "VB20", "x": 222, "y": 156, "sub": "perfil"},
    {"codigo": "B10", "x": 212, "y": 176, "sub": "perfil"},
]

# Zoom Mão/Antebraço (x: 0..190) + Pé/Tornozelo (x: 190..380), viewBox="0 0 380 240"
MAPA_DISTAL_PONTOS = [
    # Mão / Antebraço
    {"codigo": "IG4", "x": 76, "y": 90},
    {"codigo": "TA3", "x": 128, "y": 82},
    {"codigo": "ID3", "x": 144, "y": 94},
    {"codigo": "P11", "x": 42, "y": 60},
    {"codigo": "P10", "x": 64, "y": 108},
    {"codigo": "CS8", "x": 98, "y": 104},
    {"codigo": "P9", "x": 66, "y": 142},
    {"codigo": "CS7", "x": 94, "y": 144},
    {"codigo": "C7", "x": 122, "y": 144},
    {"codigo": "P7", "x": 62, "y": 172},
    {"codigo": "CS6", "x": 94, "y": 182},
    {"codigo": "TA5", "x": 132, "y": 182},
    {"codigo": "C5", "x": 120, "y": 168},
    # Pé / Tornozelo
    {"codigo": "F2", "x": 276, "y": 148},
    {"codigo": "F3", "x": 284, "y": 128},
    {"codigo": "E44", "x": 300, "y": 146},
    {"codigo": "E41", "x": 292, "y": 96},
    {"codigo": "VB41", "x": 324, "y": 126},
    {"codigo": "VB40", "x": 334, "y": 94},
    {"codigo": "BP3", "x": 250, "y": 134},
    {"codigo": "BP4", "x": 248, "y": 116},
    {"codigo": "R6", "x": 254, "y": 86},
    {"codigo": "R3", "x": 244, "y": 66},
    {"codigo": "BP6", "x": 252, "y": 32},
    {"codigo": "B60", "x": 342, "y": 68},
    {"codigo": "B62", "x": 344, "y": 86},
    {"codigo": "R1", "x": 284, "y": 196},
]


# ---------- Cinco Elementos (Wu Xing) ----------
CINCO_ELEMENTOS = [
    {
        "id": "madeira",
        "nome": "Madeira",
        "cor": "#16a34a",
        "bg": "#dcfce7",
        "cx": 210, "cy": 56,
        "zang": "Fígado (F / LR)",
        "fu": "Vesícula Biliar (VB / GB)",
        "emocao": "Raiva / Frustração / Irritabilidade",
        "virtude": "Benevolência & Planejamento",
        "estacao": "Primavera",
        "clima": "Vento",
        "sabor": "Ácido / Azedo",
        "cor_mtc": "Verde",
        "sentido": "Olhos / Visão",
        "tecido": "Tendões e Ligamentos (Unhas)",
        "fluido": "Lágrimas",
        "hora": "VB 23h–01h · F 01h–03h",
        "gera": "fogo",
        "gerado_por": "agua",
        "controla": "terra",
        "controlado_por": "metal",
        "excesso": "Cefaleia temporal, enxaqueca, irritabilidade, hipertensão, olhos vermelhos, sabor amargo, pulso em corda.",
        "deficiencia": "Tontura, visão turva, cãibras, unhas quebradiças, indecisão, fadiga ao acordar, hipomenorreia.",
        "pontos_chave": "F3 (Yuan), F8 (Mãe/Água), F2 (Filho/Fogo), VB34 (Tendões), VB20, B18 (Shu F).",
    },
    {
        "id": "fogo",
        "nome": "Fogo",
        "cor": "#dc2626",
        "bg": "#fee2e2",
        "cx": 356, "cy": 162,
        "zang": "Coração (C) e Pericárdio (CS)",
        "fu": "Intestino Delgado (ID) e Triplo Aquecedor (TA)",
        "emocao": "Alegria excessiva / Euforia / Ansiedade",
        "virtude": "Clareza mental (Shen) & Conexão",
        "estacao": "Verão",
        "clima": "Calor",
        "sabor": "Amargo",
        "cor_mtc": "Vermelho",
        "sentido": "Língua / Fala",
        "tecido": "Vasos Sanguíneos (Rosto)",
        "fluido": "Suor",
        "hora": "C 11h–13h · ID 13h–15h · CS 19h–21h · TA 21h–23h",
        "gera": "terra",
        "gerado_por": "madeira",
        "controla": "metal",
        "controlado_por": "agua",
        "excesso": "Insônia agitada, palpitações, aftas, fala rápida, face corada, ponta da língua vermelha.",
        "deficiencia": "Ansiedade com medo, memória fraca, suor espontâneo, extremidades frias, apatia, língua pálida.",
        "pontos_chave": "C7 (Yuan/Filho), CS6 (Shen/Tórax), VC17, ID3, TA5, B15 (Shu C).",
    },
    {
        "id": "terra",
        "nome": "Terra",
        "cor": "#d97706",
        "bg": "#fef3c7",
        "cx": 300, "cy": 334,
        "zang": "Baço-Pâncreas (BP / SP)",
        "fu": "Estômago (E / ST)",
        "emocao": "Preocupação / Ruminação mental",
        "virtude": "Centramento & Cuidado",
        "estacao": "Verão tardio (transições)",
        "clima": "Umidade",
        "sabor": "Doce (natural)",
        "cor_mtc": "Amarelo",
        "sentido": "Boca / Paladar",
        "tecido": "Músculos e Lábios",
        "fluido": "Saliva fina",
        "hora": "E 07h–09h · BP 09h–11h",
        "gera": "metal",
        "gerado_por": "fogo",
        "controla": "agua",
        "controlado_por": "madeira",
        "excesso": "Gastrite, refluxo, acidez, mucosidade/fleuma, sensação de peso, distensão abdominal, edemas.",
        "deficiencia": "Fadiga crônica, fezes pastosas, perda de apetite, prolapsos, hematomas fáceis, mente dispersa.",
        "pontos_chave": "E36 (He-Mar), BP3 (Yuan), BP6 (3 Yin), BP9 (Umidade), VC12 (Mu E), E40 (Mucosidade), B20 (Shu BP).",
    },
    {
        "id": "metal",
        "nome": "Metal",
        "cor": "#64748b",
        "bg": "#f1f5f9",
        "cx": 120, "cy": 334,
        "zang": "Pulmão (P / LU)",
        "fu": "Intestino Grosso (IG / LI)",
        "emocao": "Tristeza / Luto / Melancolia",
        "virtude": "Coragem & Desapego",
        "estacao": "Outono",
        "clima": "Secura",
        "sabor": "Picante",
        "cor_mtc": "Branco",
        "sentido": "Nariz / Olfato",
        "tecido": "Pele e Pelos",
        "fluido": "Muco nasal",
        "hora": "P 03h–05h · IG 05h–07h",
        "gera": "agua",
        "gerado_por": "terra",
        "controla": "madeira",
        "controlado_por": "fogo",
        "excesso": "Tosse aguda, catarro, congestão nasal, dor de garganta, constipação por Calor, dermatite aguda.",
        "deficiencia": "Falta de ar, voz baixa, resfriados frequentes (Wei Qi fraco), pele seca, sudorese diurna.",
        "pontos_chave": "P9 (Yuan/Mãe), P7 (Luo/Exterior), IG4 (Yuan), IG11 (Calor/Pele), P1 (Mu P), B13 (Shu P).",
    },
    {
        "id": "agua",
        "nome": "Água",
        "cor": "#2563eb",
        "bg": "#dbeafe",
        "cx": 64, "cy": 162,
        "zang": "Rim (R / KI)",
        "fu": "Bexiga (B / BL)",
        "emocao": "Medo / Insegurança",
        "virtude": "Vontade (Zhi) & Sabedoria",
        "estacao": "Inverno",
        "clima": "Frio",
        "sabor": "Salgado",
        "cor_mtc": "Preto / Azul escuro",
        "sentido": "Ouvidos / Audição",
        "tecido": "Ossos, Medula e Cabelos",
        "fluido": "Saliva espessa",
        "hora": "B 15h–17h · R 17h–19h",
        "gera": "madeira",
        "gerado_por": "metal",
        "controla": "fogo",
        "controlado_por": "terra",
        "excesso": "Estagnação de Água (edema acentuado), dor aguda lombar/ciática, cistite com ardência.",
        "deficiencia": "Lombalgia crônica, zumbido, fadiga profunda, frio nos pés (def. Yang) ou calor noturno/suor (def. Yin), queda de cabelo.",
        "pontos_chave": "R3 (Yuan), R6 (Yin), R1 (Ancora Yang), R7 (Mãe/Metal), B23 (Shu R), VG4 (Mingmen), B40, B60.",
    },
]

SHU_ANTIGOS = [
    {"tipo": "Jing-Poço", "funcao": "Emergências, plenitude sob o coração, desbloqueio mental", "yin": "Madeira", "yang": "Metal"},
    {"tipo": "Ying-Manancial", "funcao": "Clarifica Calor / Fogo do canal e do órgão", "yin": "Fogo", "yang": "Água"},
    {"tipo": "Shu-Riacho", "funcao": "Dor articular/peso corporal; canais Yin = Yuan-Fonte", "yin": "Terra", "yang": "Madeira"},
    {"tipo": "Jing-Rio", "funcao": "Tosse, asma, alterações vocais, febre com calafrios", "yin": "Metal", "yang": "Fogo"},
    {"tipo": "He-Mar", "funcao": "Qi rebelde, diarreia, distúrbios gastrointestinais/órgãos internos", "yin": "Água", "yang": "Terra"},
]


# ---------- Teoria Básica MTC ----------
RELOGIO_ORGANICO = [
    {"hora": "03h–05h", "orgao": "Pulmão (P)", "nota": "Início do ciclo diário; despertar nesse horário sugere desequilíbrio do Pulmão ou luto."},
    {"hora": "05h–07h", "orgao": "Intestino Grosso (IG)", "nota": "Melhor horário para hidratação e evacuação."},
    {"hora": "07h–09h", "orgao": "Estômago (E)", "nota": "Pico digestivo — ideal para a principal refeição matinal."},
    {"hora": "09h–11h", "orgao": "Baço-Pâncreas (BP)", "nota": "Transformação e transporte de Qi; bom horário para foco e trabalho intelectual."},
    {"hora": "11h–13h", "orgao": "Coração (C)", "nota": "Pico do Yang; pausa curta favorece calma do Shen."},
    {"hora": "13h–15h", "orgao": "Intestino Delgado (ID)", "nota": "Separação do puro e do impuro (digestivo e mental)."},
    {"hora": "15h–17h", "orgao": "Bexiga (B)", "nota": "Eliminação e hidratação; queda de energia pode indicar def. de Qi/Água."},
    {"hora": "17h–19h", "orgao": "Rim (R)", "nota": "Armazenamento do Jing; ótimo para desacelerar e nutrir energia basal."},
    {"hora": "19h–21h", "orgao": "Pericárdio (CS)", "nota": "Proteção do Coração; momento de convívio calmo e recuperação emocional."},
    {"hora": "21h–23h", "orgao": "Triplo Aquecedor (TA)", "nota": "Equilíbrio térmico/metabólico; preparo para o sono."},
    {"hora": "23h–01h", "orgao": "Vesícula Biliar (VB)", "nota": "Reparo celular e decisão; acordar aqui relaciona-se à estagnação de Madeira."},
    {"hora": "01h–03h", "orgao": "Fígado (F)", "nota": "Retorno e purificação do Xue; despertar com raiva/calor é típico de excesso no Fígado."},
]

MEDIDAS_CUN = [
    {"regiao": "Cabeça", "medida": "Linha anterior ↔ posterior do cabelo", "cun": "12 cun"},
    {"regiao": "Cabeça", "medida": "Entre os dois ângulos frontais do cabelo (E8–E8)", "cun": "9 cun"},
    {"regiao": "Tórax", "medida": "Entre os mamilos (ou linhas hemiclaviculares)", "cun": "8 cun"},
    {"regiao": "Tórax/Abdome", "medida": "Fúrcula esternal ↔ processo xifoide", "cun": "9 cun"},
    {"regiao": "Abdome", "medida": "Processo xifoide ↔ cicatriz umbilical", "cun": "8 cun"},
    {"regiao": "Abdome", "medida": "Cicatriz umbilical ↔ borda superior da sínfise púbica", "cun": "5 cun"},
    {"regiao": "Membro Superior", "medida": "Prega axilar anterior ↔ prega cubital (cotovelo)", "cun": "9 cun"},
    {"regiao": "Membro Superior", "medida": "Prega cubital ↔ prega do punho", "cun": "12 cun"},
    {"regiao": "Membro Inferior", "medida": "Borda superior da sínfise púbica ↔ côndilo medial do fêmur", "cun": "18 cun"},
    {"regiao": "Membro Inferior", "medida": "Abaixo da patela (E35) ↔ maléolo lateral", "cun": "16 cun"},
    {"regiao": "Membro Inferior", "medida": "Côndilo medial da tíbia ↔ maléolo medial", "cun": "13 cun"},
    {"regiao": "Dedos (mão do paciente)", "medida": "Polegar (largura IP) / 2 dedos / 3 dedos / 4 dedos", "cun": "1 / 1,5 / 2 / 3 cun"},
]

VASOS_MARAVILHOSOS = [
    {"vaso": "Du Mai (Vaso Governador)", "ponto": "ID3 (Houxi)", "par": "B62 (Shenmai)", "uso": "Coluna, nuca, pescoço, dorso, olhos internos, Yang geral."},
    {"vaso": "Ren Mai (Vaso Concepção)", "ponto": "P7 (Lieque)", "par": "R6 (Zhaohai)", "uso": "Pulmão, garganta, abdome, útero, sistema respiratório e Yin."},
    {"vaso": "Chong Mai (Penetrador)", "ponto": "BP4 (Gongsun)", "par": "CS6 (Neiguan)", "uso": "Estômago, coração, tórax, menstruação e sangue (Mar do Sangue)."},
    {"vaso": "Dai Mai (Vaso Cintura)", "ponto": "VB41 (Zulinqi)", "par": "TA5 (Waiguan)", "uso": "Lateral do corpo, têmporas, hipocôndrio, cintura, ouvidos."},
    {"vaso": "Yin Qiao Mai", "ponto": "R6 (Zhaohai)", "par": "P7 (Lieque)", "uso": "Insônia (excesso de sono/dificuldade em manter), garganta, pelve."},
    {"vaso": "Yang Qiao Mai", "ponto": "B62 (Shenmai)", "par": "ID3 (Houxi)", "uso": "Insônia por agitação, dor lombar/perna lateral, epilepsia."},
    {"vaso": "Yin Wei Mai", "ponto": "CS6 (Neiguan)", "par": "BP4 (Gongsun)", "uso": "Dor no coração/tórax, ansiedade, tristeza, náusea."},
    {"vaso": "Yang Wei Mai", "ponto": "TA5 (Waiguan)", "par": "VB41 (Zulinqi)", "uso": "Calafrios/febre alternados, dor lateral do corpo, enxaqueca."},
]

OITO_INFLUENTES = [
    {"tecido": "Órgãos (Zang)", "ponto": "F13 (Zhangmen)"},
    {"tecido": "Vísceras (Fu)", "ponto": "VC12 (Zhongwan)"},
    {"tecido": "Qi", "ponto": "VC17 (Shanzhong)"},
    {"tecido": "Sangue (Xue)", "ponto": "B17 (Geshu)"},
    {"tecido": "Tendões / Músculos", "ponto": "VB34 (Yanglingquan)"},
    {"tecido": "Vasos Sanguíneos", "ponto": "P9 (Taiyuan)"},
    {"tecido": "Ossos", "ponto": "B11 (Dazhu)"},
    {"tecido": "Medula", "ponto": "VB39 (Xuanzhong)"},
]


# ---------- Auriculoterapia (Orelha — viewBox="0 0 360 440") ----------
AURICULO_CORES = {
    "mestres": "#dc2626",
    "orgaos": "#2563eb",
    "coluna": "#059669",
    "cabeca": "#7c3aed",
}

AURICULO_PONTOS = [
    # Mestres / Triângulo Cibernético
    {"id": "shenmen", "nome": "Shenmen", "grupo": "mestres", "zona": "Fossa Triangular", "x": 164, "y": 114,
     "funcao": "Ponto mestre calmante, analgésico, anti-inflamatório e regulador do SNA.", "indicacoes": "Ansiedade, insônia, dor aguda/crônica, alergias, estresse (base do Triângulo Cibernético).", "cautela": "Cautela em gestação (evitar estímulo forte no 1º trimestre)."},
    {"id": "simpatico", "nome": "Simpático (SNA)", "grupo": "mestres", "zona": "Ramo inf. da Anti-hélice", "x": 124, "y": 146,
     "funcao": "Equilibra sistema nervoso simpático/parassimpático; vasodilatador e antiespasmódico visceral.", "indicacoes": "Dor visceral, cólicas, sudorese, taquicardia emocional, estresse (base do Triângulo Cibernético).", "cautela": ""},
    {"id": "rim", "nome": "Rim", "grupo": "mestres", "zona": "Concha Cimba", "x": 178, "y": 164,
     "funcao": "Tonifica Jing/Qi do Rim, sustenta ossos/lombar e modula inflamação.", "indicacoes": "Lombalgia, fadiga, zumbido, ansiedade/medo, queda capilar (base do Triângulo Cibernético).", "cautela": ""},
    {"id": "ponto_zero", "nome": "Ponto Zero", "grupo": "mestres", "zona": "Raiz da Hélice", "x": 174, "y": 236,
     "funcao": "Equilibra energia global, homeostase física e emocional.", "indicacoes": "Alinhamento geral, relaxamento, harmonização de outros pontos.", "cautela": ""},
    {"id": "subcortex", "nome": "Subcórtex", "grupo": "mestres", "zona": "Face interna do Antitrago", "x": 168, "y": 292,
     "funcao": "Regula excitação e inibição do córtex cerebral.", "indicacoes": "Insônia, dor crônica, tontura, hipertensão, distúrbios digestivos emocionais.", "cautela": ""},
    {"id": "endocrino", "nome": "Endócrino", "grupo": "mestres", "zona": "Incisura intertrágica", "x": 196, "y": 312,
     "funcao": "Regula eixo hormonal e processos inflamatórios/alérgicos.", "indicacoes": "TPM, menopausa, tireoide, acne, alergias, retenção hídrica.", "cautela": "Cautela em gestação."},
    {"id": "apice", "nome": "Ápice da Orelha", "grupo": "mestres", "zona": "Ápice da Hélice", "x": 192, "y": 36,
     "funcao": "Clarifica Calor, reduz febre/inflamação aguda e acalma Yang.", "indicacoes": "Enxaqueca, hipertensão, conjuntivite, urticária, febre (muito usado com sangria leve).", "cautela": "NÃO fazer sangria em pacientes anticoagulados."},

    # Órgãos internos (Conchas Cimba e Cava)
    {"id": "bexiga", "nome": "Bexiga", "grupo": "orgaos", "zona": "Concha Cimba", "x": 152, "y": 172,
     "funcao": "Regula micção e drena Umidade-Calor.", "indicacoes": "Cistite, incontinência urinária, lombalgia, enurese.", "cautela": ""},
    {"id": "ig", "nome": "Intestino Grosso", "grupo": "orgaos", "zona": "Concha Cimba", "x": 154, "y": 196,
     "funcao": "Regula o trânsito intestinal.", "indicacoes": "Constipação, diarreia, distensão abdominal, acne.", "cautela": ""},
    {"id": "id", "nome": "Intestino Delgado", "grupo": "orgaos", "zona": "Concha Cimba", "x": 172, "y": 198,
     "funcao": "Absorção digestiva e equilíbrio térmico.", "indicacoes": "Má digestão, palpitação com distensão, aftas.", "cautela": ""},
    {"id": "estomago", "nome": "Estômago", "grupo": "orgaos", "zona": "Raiz da Hélice (borda)", "x": 192, "y": 218,
     "funcao": "Harmoniza digestão e acalma o Qi rebelde.", "indicacoes": "Gastrite, refluxo, náusea, azia, compulsão alimentar.", "cautela": ""},
    {"id": "figado", "nome": "Fígado", "grupo": "orgaos", "zona": "Concha Cimba (post.)", "x": 146, "y": 216,
     "funcao": "Circula Qi, nutre Xue e acalma irritabilidade.", "indicacoes": "Estresse, raiva, enxaqueca, TPM, tensão muscular, problemas oculares.", "cautela": ""},
    {"id": "vb", "nome": "Vesícula Biliar", "grupo": "orgaos", "zona": "Concha Cimba", "x": 162, "y": 182,
     "funcao": "Alivia dor lateral e má digestão de gorduras.", "indicacoes": "Enxaqueca temporal, sabor amargo, indecisão, ciatalgia.", "cautela": ""},
    {"id": "baco", "nome": "Baço", "grupo": "orgaos", "zona": "Concha Cava (sup.)", "x": 148, "y": 244,
     "funcao": "Tonifica Qi digestivo e reduz Umidade/preocupação.", "indicacoes": "Inchaço, compulsão por doce, fadiga, preocupação excessiva.", "cautela": ""},
    {"id": "coracao", "nome": "Coração", "grupo": "orgaos", "zona": "Centro da Concha Cava", "x": 176, "y": 258,
     "funcao": "Acalma o Shen e harmoniza o ritmo cardíaco.", "indicacoes": "Insônia, ansiedade, palpitação, sudorese noturna.", "cautela": ""},
    {"id": "pulmao", "nome": "Pulmão", "grupo": "orgaos", "zona": "Concha Cava (ao redor do C)", "x": 156, "y": 270,
     "funcao": "Beneficia respiração, pele e processo de luto.", "indicacoes": "Asma, rinite, tosse, tabagismo, eczema, tristeza.", "cautela": ""},
    {"id": "ta", "nome": "Triplo Aquecedor", "grupo": "orgaos", "zona": "Concha Cava (inf.)", "x": 186, "y": 284,
     "funcao": "Regula líquidos, temperatura e vias metabólicas.", "indicacoes": "Edema, constipação, distensão, zumbido.", "cautela": ""},
    {"id": "boca_esofago", "nome": "Boca / Esôfago", "grupo": "orgaos", "zona": "Concha Cava (ant.)", "x": 204, "y": 236,
     "funcao": "Controla reflexo oral e deglutição.", "indicacoes": "Aftas, náusea, refluxo, ansiedade oral / tabagismo.", "cautela": ""},

    # Coluna, Membros e Dor (Anti-hélice e Fossa Escafoide)
    {"id": "cervical", "nome": "Coluna Cervical", "grupo": "coluna", "zona": "Anti-hélice (inf.)", "x": 124, "y": 268,
     "funcao": "Alivia dor e rigidez no pescoço.", "indicacoes": "Cervicalgia, torcicolo, hérnia cervical, cefaleia tensional.", "cautela": ""},
    {"id": "toracica", "nome": "Coluna Torácica", "grupo": "coluna", "zona": "Anti-hélice (média)", "x": 116, "y": 224,
     "funcao": "Alivia dor nas costas médias e tensão interescapular.", "indicacoes": "Dorsalgia, escoliose, tensão postural.", "cautela": ""},
    {"id": "lombar", "nome": "Coluna Lombar", "grupo": "coluna", "zona": "Anti-hélice (sup.)", "x": 120, "y": 184,
     "funcao": "Alivia dor e travamento lombar.", "indicacoes": "Lombalgia aguda/crônica, hérnia lombar.", "cautela": ""},
    {"id": "sacro", "nome": "Sacro / Cóccix", "grupo": "coluna", "zona": "Anti-hélice (sup.)", "x": 134, "y": 162,
     "funcao": "Regula região sacral e pélvica.", "indicacoes": "Dor sacral, cóccix, desconforto pélvico.", "cautela": "Cautela em gestação."},
    {"id": "ciatico", "nome": "Nervo Ciático", "grupo": "coluna", "zona": "Ramo inf. da Anti-hélice", "x": 146, "y": 142,
     "funcao": "Alivia irradiação dolorosa do nervo ciático.", "indicacoes": "Ciatalgia, lombociatalgia, formigamento em membros inferiores.", "cautela": ""},
    {"id": "ombro", "nome": "Ombro", "grupo": "coluna", "zona": "Fossa Escafoide", "x": 86, "y": 236,
     "funcao": "Analgesia articular do ombro.", "indicacoes": "Bursite, tendinite, ombro congelado, dor muscular.", "cautela": ""},
    {"id": "cotovelo", "nome": "Cotovelo / Punho", "grupo": "coluna", "zona": "Fossa Escafoide (sup.)", "x": 88, "y": 190,
     "funcao": "Analgesia de membro superior.", "indicacoes": "Epicondilite, tendinite do punho, túnel do carpo.", "cautela": ""},
    {"id": "joelho", "nome": "Joelho", "grupo": "coluna", "zona": "Ramo sup. da Anti-hélice", "x": 142, "y": 98,
     "funcao": "Reduz dor e inflamação do joelho.", "indicacoes": "Artrose, condromalácia, entorse de joelho.", "cautela": ""},
    {"id": "tornozelo", "nome": "Tornozelo / Pé", "grupo": "coluna", "zona": "Ramo sup. da Anti-hélice (topo)", "x": 148, "y": 68,
     "funcao": "Alivia dor em tornozelo e região plantar.", "indicacoes": "Entorse, fascite plantar, esporão de calcâneo.", "cautela": ""},

    # Cabeça, Sentidos e Emocional (Antitrago, Trago e Lóbulo)
    {"id": "occipital", "nome": "Occipital", "grupo": "cabeca", "zona": "Antitrago (post.)", "x": 128, "y": 308,
     "funcao": "Acalma dor na nuca e tontura.", "indicacoes": "Cefaleia occipital, vertigem, insônia, ansiedade.", "cautela": ""},
    {"id": "temporal", "nome": "Temporal / Taiyang", "grupo": "cabeca", "zona": "Antitrago (médio)", "x": 152, "y": 324,
     "funcao": "Analgesia específica para enxaqueca lateral.", "indicacoes": "Enxaqueca, cefaleia temporal, pressão nas têmporas.", "cautela": ""},
    {"id": "frontal", "nome": "Frontal", "grupo": "cabeca", "zona": "Antitrago (ant.)", "x": 176, "y": 328,
     "funcao": "Desobstrui seios da face e dor na testa.", "indicacoes": "Cefaleia frontal, sinusite, rinite, dificuldade de concentração.", "cautela": ""},
    {"id": "fome", "nome": "Fome", "grupo": "cabeca", "zona": "Trago", "x": 244, "y": 246,
     "funcao": "Modula saciedade e ansiedade alimentar.", "indicacoes": "Compulsão alimentar, apoio em controle de peso.", "cautela": ""},
    {"id": "ansiedade", "nome": "Ansiedade / Neurastenia", "grupo": "cabeca", "zona": "Lóbulo (inf.)", "x": 158, "y": 366,
     "funcao": "Acalma pensamentos acelerados e melhora o sono.", "indicacoes": "Ansiedade, estresse crônico, insônia, irritabilidade.", "cautela": ""},
    {"id": "olho", "nome": "Olho", "grupo": "cabeca", "zona": "Centro do Lóbulo", "x": 182, "y": 382,
     "funcao": "Beneficia a acuidade e conforto visual.", "indicacoes": "Vista cansada, conjuntivite, olho seco.", "cautela": ""},
    {"id": "atm", "nome": "ATM / Maxilar", "grupo": "cabeca", "zona": "Lóbulo (lat.)", "x": 124, "y": 356,
     "funcao": "Relaxa musculatura mastigatória.", "indicacoes": "Bruxismo, disfunção da ATM, dor dental.", "cautela": ""},
]

AURICULO_ZONAS = [
    {"texto": "Hélice", "x": 62, "y": 98},
    {"texto": "Fossa Triangular", "x": 168, "y": 82},
    {"texto": "Fossa Escafoide", "x": 66, "y": 220},
    {"texto": "Anti-hélice (coluna)", "x": 76, "y": 156},
    {"texto": "Concha Cimba", "x": 180, "y": 146},
    {"texto": "Concha Cava", "x": 176, "y": 272},
    {"texto": "Trago", "x": 278, "y": 242},
    {"texto": "Antitrago", "x": 148, "y": 340},
    {"texto": "Lóbulo (cabeça)", "x": 166, "y": 414},
]

AURICULO_PROTOCOLOS = [
    {
        "id": "ansiedade",
        "nome": "Ansiedade, Estresse & Insônia",
        "pontos": ["shenmen", "rim", "simpatico", "coracao", "subcortex", "ansiedade"],
        "obs": "Triângulo Cibernético + Coração + Subcórtex + Ansiedade. Orientar pressão leve 3x/dia e antes de dormir.",
    },
    {
        "id": "lombalgia",
        "nome": "Lombalgia & Ciatalgia",
        "pontos": ["shenmen", "rim", "simpatico", "lombar", "sacro", "ciatico"],
        "obs": "Triângulo Cibernético + coluna lombar/sacro + nervo ciático. Associar ao lado doloroso.",
    },
    {
        "id": "cefaleia",
        "nome": "Cefaleia & Enxaqueca",
        "pontos": ["shenmen", "figado", "vb", "temporal", "occipital", "subcortex"],
        "obs": "Em crise aguda, sangria leve no Ápice pode ser considerada (se não houver anticoagulante).",
    },
    {
        "id": "cervical",
        "nome": "Cervicalgia, Ombro & ATM",
        "pontos": ["shenmen", "rim", "cervical", "ombro", "atm", "subcortex"],
        "obs": "Excelente para bruxismo e tensão postural de computador.",
    },
    {
        "id": "digestao",
        "nome": "Digestão, Gastrite & Controle de Apetite",
        "pontos": ["shenmen", "simpatico", "estomago", "baco", "figado", "fome"],
        "obs": "Pressionar Fome 15 min antes das principais refeições quando objetivo for saciedade.",
    },
    {
        "id": "tabagismo",
        "nome": "Compulsão & Apoio ao Tabagismo (NADA)",
        "pontos": ["shenmen", "simpatico", "rim", "figado", "pulmao", "boca_esofago"],
        "obs": "Baseado no protocolo internacional NADA (5 pontos principais + Boca/Esôfago).",
    },
]


def contexto_base_mtc() -> dict:
    pontos = construir_catalogo_tecnico()
    meridianos = []
    vistos = set()
    for p in pontos:
        if p["meridiano"] not in vistos:
            vistos.add(p["meridiano"])
            meridianos.append(p["meridiano"])
    return {
        "pontos": pontos,
        "meridianos": meridianos,
        "elementos_lista": ["Madeira", "Fogo", "Terra", "Metal", "Água", "Extra"],
        "mapa_lateral": MAPA_LATERAL_PONTOS,
        "mapa_cabeca": MAPA_CABECA_PONTOS,
        "mapa_distal": MAPA_DISTAL_PONTOS,
        "cinco_elementos": CINCO_ELEMENTOS,
        "shu_antigos": SHU_ANTIGOS,
        "relogio_organico": RELOGIO_ORGANICO,
        "medidas_cun": MEDIDAS_CUN,
        "vasos_maravilhosos": VASOS_MARAVILHOSOS,
        "oito_influentes": OITO_INFLUENTES,
        "auriculo_pontos": AURICULO_PONTOS,
        "auriculo_cores": AURICULO_CORES,
        "auriculo_zonas": AURICULO_ZONAS,
        "auriculo_protocolos": AURICULO_PROTOCOLOS,
    }
