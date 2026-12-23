"""Atlas anatômico de pontos de Acupuntura (MTC) e resolvedor inteligente.

Unifica nomenclaturas PT (VG20, VB20, E36, B23, CS6, R3, F3, BP6, IG4...),
OMS/EN (GV20, GB20, ST36, BL23, PC6, KI3/K3, LR3/LV3, SP6, LI4...), Pinyin
(Baihui, Fengchi, Zusanli, Yintang, Neiguan, Shenshu...) e aliases frequentes
gerados por LLMs.

Coordenadas do corpo usam viewBox="0 0 240 470" (eixo central x=120).
Para pontos bilaterais, (x, y) representa o lado esquerdo da imagem (x <= 120);
o espelho simétrico no lado direito é (240 - x, y).
  - Na vista ANTERIOR: lado esquerdo da imagem = D (direita do paciente),
    lado direito da imagem = E (esquerda do paciente).
  - Na vista POSTERIOR: lado esquerdo da imagem = E (esquerda do paciente),
    lado direito da imagem = D (direita do paciente).

Coordenadas auriculares usam viewBox="0 0 220 280".
"""

import re
import unicodedata

# Helper compacto para declarar pontos com menos repetição
def _pt(
    codigo: str,
    nome: str,
    meridiano: str,
    vista: str,
    x: int,
    y: int,
    *,
    intl: str = "",
    aliases: tuple[str, ...] = (),
    bilateral: bool = True,
    cautela_gestacao: bool = False,
) -> dict:
    return {
        "codigo": codigo,
        "intl": intl,
        "aliases": list(aliases),
        "nome": nome,
        "meridiano": meridiano,
        "vista": vista,
        "x": x,
        "y": y,
        "bilateral": bilateral,
        "cautela_gestacao": cautela_gestacao,
    }


ATLAS_PONTOS: list[dict] = [
    # ---------- Vaso Governador (VG / GV / DU) ----------
    _pt("VG20", "Baihui", "Vaso Governador (VG / GV)", "anterior", 120, 18, intl="GV20", aliases=("DU20",), bilateral=False),
    _pt("VG24", "Shenting", "Vaso Governador (VG / GV)", "anterior", 120, 31, intl="GV24", aliases=("DU24",), bilateral=False),
    _pt("VG26", "Shuigou / Renzhong", "Vaso Governador (VG / GV)", "anterior", 120, 62, intl="GV26", aliases=("DU26", "Renzhong", "Shuigou"), bilateral=False),
    _pt("VG16", "Fengfu", "Vaso Governador (VG / GV)", "posterior", 120, 56, intl="GV16", aliases=("DU16",), bilateral=False),
    _pt("VG14", "Dazhui", "Vaso Governador (VG / GV)", "posterior", 120, 88, intl="GV14", aliases=("DU14",), bilateral=False),
    _pt("VG12", "Shenzhu", "Vaso Governador (VG / GV)", "posterior", 120, 118, intl="GV12", aliases=("DU12",), bilateral=False),
    _pt("VG9", "Zhiyang", "Vaso Governador (VG / GV)", "posterior", 120, 152, intl="GV9", aliases=("DU9",), bilateral=False),
    _pt("VG4", "Mingmen", "Vaso Governador (VG / GV)", "posterior", 120, 200, intl="GV4", aliases=("DU4",), bilateral=False),
    _pt("VG3", "Yaoyangguan", "Vaso Governador (VG / GV)", "posterior", 120, 218, intl="GV3", aliases=("DU3",), bilateral=False),

    # ---------- Vaso Concepção (VC / CV / RN) ----------
    _pt("VC22", "Tiantu", "Vaso Concepção (VC / CV)", "anterior", 120, 95, intl="CV22", aliases=("RN22",), bilateral=False),
    _pt("VC17", "Shanzhong / Danzhong", "Vaso Concepção (VC / CV)", "anterior", 120, 134, intl="CV17", aliases=("RN17", "Danzhong"), bilateral=False),
    _pt("VC14", "Juque", "Vaso Concepção (VC / CV)", "anterior", 120, 160, intl="CV14", aliases=("RN14",), bilateral=False),
    _pt("VC12", "Zhongwan", "Vaso Concepção (VC / CV)", "anterior", 120, 174, intl="CV12", aliases=("RN12",), bilateral=False),
    _pt("VC10", "Xiawan", "Vaso Concepção (VC / CV)", "anterior", 120, 188, intl="CV10", aliases=("RN10",), bilateral=False),
    _pt("VC8", "Shenque", "Vaso Concepção (VC / CV)", "anterior", 120, 200, intl="CV8", aliases=("RN8",), bilateral=False),
    _pt("VC6", "Qihai", "Vaso Concepção (VC / CV)", "anterior", 120, 214, intl="CV6", aliases=("RN6",), bilateral=False, cautela_gestacao=True),
    _pt("VC5", "Shimen", "Vaso Concepção (VC / CV)", "anterior", 120, 222, intl="CV5", aliases=("RN5",), bilateral=False, cautela_gestacao=True),
    _pt("VC4", "Guanyuan", "Vaso Concepção (VC / CV)", "anterior", 120, 230, intl="CV4", aliases=("RN4",), bilateral=False, cautela_gestacao=True),
    _pt("VC3", "Zhongji", "Vaso Concepção (VC / CV)", "anterior", 120, 240, intl="CV3", aliases=("RN3",), bilateral=False, cautela_gestacao=True),

    # ---------- Extras & Cabeça / Face ----------
    _pt("EX-HN3", "Yintang", "Extras & Ashi", "anterior", 120, 42, intl="EX-HN3", aliases=("Yintang", "EXHN3", "MHN3", "GV24.5"), bilateral=False),
    _pt("EX-HN5", "Taiyang", "Extras & Ashi", "anterior", 102, 44, intl="EX-HN5", aliases=("Taiyang", "EXHN5")),
    _pt("EX-HN1", "Sishencong", "Extras & Ashi", "anterior", 109, 21, intl="EX-HN1", aliases=("Sishencong", "EXHN1")),
    _pt("EX-B2", "Jiaji (Huatuo)", "Extras & Ashi", "posterior", 111, 186, intl="EX-B2", aliases=("Huatuo Jiaji", "Huatuojiaji", "Jiaji")),
    _pt("EX-LE4", "Neixiyan", "Extras & Ashi", "anterior", 103, 336, intl="EX-LE4", aliases=("Neixiyan", "Xiyan")),
    _pt("EX-LE2", "Heding", "Extras & Ashi", "anterior", 98, 320, intl="EX-LE2", aliases=("Heding",)),
    _pt("EX-UE9", "Baxie", "Extras & Ashi", "anterior", 30, 250, intl="EX-UE9", aliases=("Baxie",)),
    _pt("EX-LE10", "Bafeng", "Extras & Ashi", "anterior", 94, 438, intl="EX-LE10", aliases=("Bafeng",)),
    _pt("ASHI-LOMBAR", "Ashi Lombar", "Extras & Ashi", "posterior", 102, 208, aliases=("Ashi lombares", "Ashi lombar", "Ashi paravertebral")),
    _pt("ASHI-CERVICAL", "Ashi Cervical", "Extras & Ashi", "posterior", 106, 76, aliases=("Ashi cervical",)),
    _pt("ASHI-OMBRO", "Ashi Ombro", "Extras & Ashi", "posterior", 76, 102, aliases=("Ashi ombro", "Ashi trapezio")),
    _pt("ASHI-JOELHO", "Ashi Joelho", "Extras & Ashi", "anterior", 96, 334, aliases=("Ashi joelho",)),

    # ---------- Pulmão (P / LU) ----------
    _pt("P1", "Zhongfu", "Pulmão (P / LU)", "anterior", 84, 110, intl="LU1"),
    _pt("P5", "Chize", "Pulmão (P / LU)", "anterior", 58, 174, intl="LU5"),
    _pt("P7", "Lieque", "Pulmão (P / LU)", "anterior", 41, 218, intl="LU7"),
    _pt("P9", "Taiyuan", "Pulmão (P / LU)", "anterior", 38, 228, intl="LU9"),
    _pt("P10", "Yuji", "Pulmão (P / LU)", "anterior", 33, 240, intl="LU10"),
    _pt("P11", "Shaoshang", "Pulmão (P / LU)", "anterior", 24, 256, intl="LU11"),

    # ---------- Intestino Grosso (IG / LI) ----------
    _pt("IG4", "Hegu", "Intestino Grosso (IG / LI)", "anterior", 30, 242, intl="LI4", cautela_gestacao=True),
    _pt("IG10", "Shousanli", "Intestino Grosso (IG / LI)", "anterior", 52, 186, intl="LI10"),
    _pt("IG11", "Quchi", "Intestino Grosso (IG / LI)", "anterior", 55, 170, intl="LI11"),
    _pt("IG14", "Binao", "Intestino Grosso (IG / LI)", "anterior", 64, 134, intl="LI14"),
    _pt("IG15", "Jianyu", "Intestino Grosso (IG / LI)", "anterior", 68, 102, intl="LI15"),
    _pt("IG20", "Yingxiang", "Intestino Grosso (IG / LI)", "anterior", 111, 56, intl="LI20"),

    # ---------- Estômago (E / ST) ----------
    _pt("E2", "Sibai", "Estômago (E / ST)", "anterior", 108, 49, intl="ST2"),
    _pt("E4", "Dicang", "Estômago (E / ST)", "anterior", 109, 66, intl="ST4"),
    _pt("E6", "Jiache", "Estômago (E / ST)", "anterior", 99, 68, intl="ST6"),
    _pt("E7", "Xiaguan", "Estômago (E / ST)", "anterior", 99, 55, intl="ST7"),
    _pt("E8", "Touwei", "Estômago (E / ST)", "anterior", 101, 29, intl="ST8"),
    _pt("E12", "Quepen", "Estômago (E / ST)", "anterior", 100, 92, intl="ST12", cautela_gestacao=True),
    _pt("E21", "Liangmen", "Estômago (E / ST)", "anterior", 104, 174, intl="ST21"),
    _pt("E25", "Tianshu", "Estômago (E / ST)", "anterior", 102, 200, intl="ST25"),
    _pt("E28", "Shuidao", "Estômago (E / ST)", "anterior", 102, 228, intl="ST28"),
    _pt("E34", "Liangqiu", "Estômago (E / ST)", "anterior", 92, 308, intl="ST34"),
    _pt("E35", "Dubi", "Estômago (E / ST)", "anterior", 93, 336, intl="ST35"),
    _pt("E36", "Zusanli", "Estômago (E / ST)", "anterior", 92, 356, intl="ST36"),
    _pt("E37", "Shangjuxu", "Estômago (E / ST)", "anterior", 92, 376, intl="ST37"),
    _pt("E40", "Fenglong", "Estômago (E / ST)", "anterior", 88, 392, intl="ST40"),
    _pt("E41", "Jiexi", "Estômago (E / ST)", "anterior", 95, 426, intl="ST41"),
    _pt("E44", "Neiting", "Estômago (E / ST)", "anterior", 93, 444, intl="ST44"),

    # ---------- Baço-Pâncreas (BP / SP) ----------
    _pt("BP3", "Taibai", "Baço-Pâncreas (BP / SP)", "anterior", 108, 444, intl="SP3"),
    _pt("BP4", "Gongsun", "Baço-Pâncreas (BP / SP)", "anterior", 107, 434, intl="SP4"),
    _pt("BP6", "Sanyinjiao", "Baço-Pâncreas (BP / SP)", "anterior", 104, 404, intl="SP6", cautela_gestacao=True),
    _pt("BP9", "Yinlingquan", "Baço-Pâncreas (BP / SP)", "anterior", 104, 348, intl="SP9"),
    _pt("BP10", "Xuehai", "Baço-Pâncreas (BP / SP)", "anterior", 104, 306, intl="SP10"),
    _pt("BP15", "Daheng", "Baço-Pâncreas (BP / SP)", "anterior", 88, 200, intl="SP15"),

    # ---------- Coração (C / HT) ----------
    _pt("C3", "Shaohai", "Coração (C / HT)", "anterior", 66, 178, intl="HT3"),
    _pt("C5", "Tongli", "Coração (C / HT)", "anterior", 47, 218, intl="HT5"),
    _pt("C6", "Yinxi", "Coração (C / HT)", "anterior", 44, 224, intl="HT6"),
    _pt("C7", "Shenmen", "Coração (C / HT)", "anterior", 42, 232, intl="HT7"),

    # ---------- Intestino Delgado (ID / SI) ----------
    _pt("ID3", "Houxi", "Intestino Delgado (ID / SI)", "posterior", 28, 240, intl="SI3"),
    _pt("ID6", "Yanglao", "Intestino Delgado (ID / SI)", "posterior", 36, 224, intl="SI6"),
    _pt("ID9", "Jianzhen", "Intestino Delgado (ID / SI)", "posterior", 74, 126, intl="SI9"),
    _pt("ID11", "Tianzong", "Intestino Delgado (ID / SI)", "posterior", 84, 128, intl="SI11"),
    _pt("ID14", "Jianwaishu", "Intestino Delgado (ID / SI)", "posterior", 94, 102, intl="SI14"),
    _pt("ID15", "Jianzhongshu", "Intestino Delgado (ID / SI)", "posterior", 104, 92, intl="SI15"),
    _pt("ID19", "Tinggong", "Intestino Delgado (ID / SI)", "anterior", 96, 52, intl="SI19"),

    # ---------- Bexiga (B / BL) ----------
    _pt("B2", "Zanzhu / Cuanzhu", "Bexiga (B / BL)", "anterior", 112, 40, intl="BL2", aliases=("Cuanzhu", "Zanzhu")),
    _pt("B10", "Tianzhu", "Bexiga (B / BL)", "posterior", 110, 62, intl="BL10"),
    _pt("B11", "Dazhu", "Bexiga (B / BL)", "posterior", 105, 98, intl="BL11"),
    _pt("B12", "Fengmen", "Bexiga (B / BL)", "posterior", 105, 108, intl="BL12"),
    _pt("B13", "Feishu", "Bexiga (B / BL)", "posterior", 105, 118, intl="BL13"),
    _pt("B14", "Jueyinshu", "Bexiga (B / BL)", "posterior", 105, 128, intl="BL14"),
    _pt("B15", "Xinshu", "Bexiga (B / BL)", "posterior", 105, 138, intl="BL15"),
    _pt("B17", "Geshu", "Bexiga (B / BL)", "posterior", 105, 152, intl="BL17"),
    _pt("B18", "Ganshu", "Bexiga (B / BL)", "posterior", 105, 164, intl="BL18"),
    _pt("B19", "Danshu", "Bexiga (B / BL)", "posterior", 105, 174, intl="BL19"),
    _pt("B20", "Pishu", "Bexiga (B / BL)", "posterior", 105, 182, intl="BL20"),
    _pt("B21", "Weishu", "Bexiga (B / BL)", "posterior", 105, 190, intl="BL21"),
    _pt("B23", "Shenshu", "Bexiga (B / BL)", "posterior", 105, 200, intl="BL23"),
    _pt("B25", "Dachangshu", "Bexiga (B / BL)", "posterior", 105, 218, intl="BL25"),
    _pt("B28", "Pangguangshu", "Bexiga (B / BL)", "posterior", 105, 232, intl="BL28"),
    _pt("B31", "Shangliao", "Bexiga (B / BL)", "posterior", 109, 230, intl="BL31", cautela_gestacao=True),
    _pt("B32", "Ciliao", "Bexiga (B / BL)", "posterior", 109, 238, intl="BL32", cautela_gestacao=True),
    _pt("B33", "Zhongliao", "Bexiga (B / BL)", "posterior", 109, 246, intl="BL33", cautela_gestacao=True),
    _pt("B34", "Xialiao", "Bexiga (B / BL)", "posterior", 109, 254, intl="BL34", cautela_gestacao=True),
    _pt("B40", "Weizhong", "Bexiga (B / BL)", "posterior", 98, 336, intl="BL40"),
    _pt("B52", "Zhishi", "Bexiga (B / BL)", "posterior", 90, 200, intl="BL52"),
    _pt("B57", "Chengshan", "Bexiga (B / BL)", "posterior", 98, 382, intl="BL57"),
    _pt("B60", "Kunlun", "Bexiga (B / BL)", "posterior", 90, 424, intl="BL60", cautela_gestacao=True),
    _pt("B62", "Shenmai", "Bexiga (B / BL)", "posterior", 89, 434, intl="BL62"),
    _pt("B67", "Zhiyin", "Bexiga (B / BL)", "posterior", 86, 449, intl="BL67", cautela_gestacao=True),

    # ---------- Rim (R / KI / K) ----------
    _pt("R1", "Yongquan", "Rim (R / KI)", "posterior", 96, 448, intl="KI1", aliases=("K1", "KD1")),
    _pt("R3", "Taixi", "Rim (R / KI)", "posterior", 106, 424, intl="KI3", aliases=("K3", "KD3")),
    _pt("R6", "Zhaohai", "Rim (R / KI)", "anterior", 106, 430, intl="KI6", aliases=("K6", "KD6")),
    _pt("R7", "Fuliu", "Rim (R / KI)", "posterior", 106, 408, intl="KI7", aliases=("K7", "KD7")),
    _pt("R10", "Yingu", "Rim (R / KI)", "posterior", 106, 336, intl="KI10", aliases=("K10", "KD10")),
    _pt("R27", "Shufu", "Rim (R / KI)", "anterior", 106, 102, intl="KI27", aliases=("K27", "KD27")),

    # ---------- Pericárdio / Circulação-Sexo (CS / PC) ----------
    _pt("CS3", "Quze", "Pericárdio (CS / PC)", "anterior", 62, 176, intl="PC3", aliases=("MC3",)),
    _pt("CS6", "Neiguan", "Pericárdio (CS / PC)", "anterior", 47, 210, intl="PC6", aliases=("MC6",)),
    _pt("CS7", "Daling", "Pericárdio (CS / PC)", "anterior", 39, 232, intl="PC7", aliases=("MC7",)),
    _pt("CS8", "Laogong", "Pericárdio (CS / PC)", "anterior", 31, 248, intl="PC8", aliases=("MC8",)),

    # ---------- Triplo Aquecedor (TA / TE / SJ) ----------
    _pt("TA3", "Zhongzhu", "Triplo Aquecedor (TA / SJ)", "posterior", 30, 246, intl="TE3", aliases=("SJ3",)),
    _pt("TA5", "Waiguan", "Triplo Aquecedor (TA / SJ)", "posterior", 45, 210, intl="TE5", aliases=("SJ5",)),
    _pt("TA14", "Jianliao", "Triplo Aquecedor (TA / SJ)", "posterior", 66, 106, intl="TE14", aliases=("SJ14",)),
    _pt("TA15", "Tianliao", "Triplo Aquecedor (TA / SJ)", "posterior", 84, 98, intl="TE15", aliases=("SJ15",)),
    _pt("TA17", "Yifeng", "Triplo Aquecedor (TA / SJ)", "posterior", 100, 56, intl="TE17", aliases=("SJ17",)),
    _pt("TA23", "Sizhukong", "Triplo Aquecedor (TA / SJ)", "anterior", 103, 40, intl="TE23", aliases=("SJ23",)),

    # ---------- Vesícula Biliar (VB / GB) ----------
    _pt("VB14", "Yangbai", "Vesícula Biliar (VB / GB)", "anterior", 110, 34, intl="GB14"),
    _pt("VB20", "Fengchi", "Vesícula Biliar (VB / GB)", "posterior", 104, 64, intl="GB20"),
    _pt("VB21", "Jianjing", "Vesícula Biliar (VB / GB)", "posterior", 86, 90, intl="GB21", cautela_gestacao=True),
    _pt("VB26", "Daimai", "Vesícula Biliar (VB / GB)", "anterior", 84, 204, intl="GB26"),
    _pt("VB30", "Huantiao", "Vesícula Biliar (VB / GB)", "posterior", 82, 250, intl="GB30"),
    _pt("VB31", "Fengshi", "Vesícula Biliar (VB / GB)", "anterior", 82, 286, intl="GB31"),
    _pt("VB34", "Yanglingquan", "Vesícula Biliar (VB / GB)", "anterior", 85, 352, intl="GB34"),
    _pt("VB39", "Xuanzhong", "Vesícula Biliar (VB / GB)", "anterior", 86, 406, intl="GB39"),
    _pt("VB40", "Qiuxu", "Vesícula Biliar (VB / GB)", "anterior", 86, 426, intl="GB40"),
    _pt("VB41", "Zulinqi", "Vesícula Biliar (VB / GB)", "anterior", 88, 438, intl="GB41"),

    # ---------- Fígado (F / LR / LV) ----------
    _pt("F2", "Xingjian", "Fígado (F / LR)", "anterior", 103, 444, intl="LR2", aliases=("LV2", "LIV2")),
    _pt("F3", "Taichong", "Fígado (F / LR)", "anterior", 102, 435, intl="LR3", aliases=("LV3", "LIV3")),
    _pt("F8", "Ququan", "Fígado (F / LR)", "anterior", 107, 336, intl="LR8", aliases=("LV8", "LIV8")),
    _pt("F13", "Zhangmen", "Fígado (F / LR)", "anterior", 84, 186, intl="LR13", aliases=("LV13", "LIV13")),
    _pt("F14", "Qimen", "Fígado (F / LR)", "anterior", 94, 152, intl="LR14", aliases=("LV14", "LIV14")),

    # ---------- Auriculoterapia ----------
    _pt("Aur-Shenmen", "Shenmen (Auricular)", "Auriculoterapia", "auricular", 102, 74, aliases=("Shenmen auricular", "Auricular Shenmen"), bilateral=False, cautela_gestacao=True),
    _pt("Aur-Simpático", "Simpático (Auricular)", "Auriculoterapia", "auricular", 78, 92, aliases=("Simpatico",), bilateral=False),
    _pt("Aur-Rim", "Rim (Auricular)", "Auriculoterapia", "auricular", 112, 108, bilateral=False),
    _pt("Aur-Fígado", "Fígado (Auricular)", "Auriculoterapia", "auricular", 122, 134, aliases=("Figado auricular",), bilateral=False),
    _pt("Aur-Baço", "Baço (Auricular)", "Auriculoterapia", "auricular", 104, 144, bilateral=False),
    _pt("Aur-Estômago", "Estômago (Auricular)", "Auriculoterapia", "auricular", 108, 128, bilateral=False),
    _pt("Aur-Coração", "Coração (Auricular)", "Auriculoterapia", "auricular", 114, 162, bilateral=False),
    _pt("Aur-Pulmão", "Pulmão (Auricular)", "Auriculoterapia", "auricular", 100, 168, bilateral=False),
    _pt("Aur-Ansiedade", "Ansiedade / Neurastenia", "Auriculoterapia", "auricular", 92, 224, bilateral=False),
    _pt("Aur-Subcórtex", "Subcórtex", "Auriculoterapia", "auricular", 106, 184, aliases=("Subcortex",), bilateral=False),
    _pt("Aur-Lombar", "Coluna Lombar", "Auriculoterapia", "auricular", 80, 128, aliases=("Lombar auricular",), bilateral=False),
    _pt("Aur-Cervical", "Coluna Cervical", "Auriculoterapia", "auricular", 76, 168, aliases=("Cervical auricular",), bilateral=False),
    _pt("Aur-Ciático", "Ciático (Auricular)", "Auriculoterapia", "auricular", 88, 106, aliases=("Ciatico",), bilateral=False),
    _pt("Aur-Fome", "Fome (Auricular)", "Auriculoterapia", "auricular", 150, 166, bilateral=False),
    _pt("Aur-Olho", "Olho (Auricular)", "Auriculoterapia", "auricular", 112, 232, bilateral=False),
    _pt("Aur-Endócrino", "Endócrino (Auricular)", "Auriculoterapia", "auricular", 116, 198, aliases=("Endocrino", "Endocrino auricular"), bilateral=False, cautela_gestacao=True),
    _pt("Aur-Ápice", "Ápice da Orelha", "Auriculoterapia", "auricular", 118, 24, aliases=("Apice", "Apice da orelha"), bilateral=False),
    _pt("Aur-Boca", "Boca / Esôfago", "Auriculoterapia", "auricular", 122, 150, aliases=("Boca/Esofago", "Esofago", "Boca auricular"), bilateral=False),
    _pt("Aur-ATM", "ATM / Maxilar", "Auriculoterapia", "auricular", 76, 224, aliases=("Maxilar", "Bruxismo", "ATM auricular"), bilateral=False),
    _pt("Aur-Temporal", "Temporal / Taiyang", "Auriculoterapia", "auricular", 94, 204, aliases=("Taiyang auricular", "Temporal auricular"), bilateral=False),
    _pt("Aur-Occipital", "Occipital (Auricular)", "Auriculoterapia", "auricular", 78, 194, aliases=("Occipital auricular",), bilateral=False),
    _pt("Aur-Frontal", "Frontal (Auricular)", "Auriculoterapia", "auricular", 108, 206, aliases=("Frontal auricular",), bilateral=False),
    _pt("Aur-Ombro", "Ombro (Auricular)", "Auriculoterapia", "auricular", 54, 150, aliases=("Ombro auricular",), bilateral=False),
    _pt("Aur-Joelho", "Joelho (Auricular)", "Auriculoterapia", "auricular", 88, 64, aliases=("Joelho auricular",), bilateral=False),
    _pt("Aur-Sacro", "Sacro / Cóccix", "Auriculoterapia", "auricular", 84, 104, aliases=("Sacro auricular", "Coccix", "Sacro"), bilateral=False, cautela_gestacao=True),
    _pt("Aur-Ponto Zero", "Ponto Zero", "Auriculoterapia", "auricular", 106, 150, aliases=("Ponto Zero", "Zero"), bilateral=False),
    _pt("Aur-Alergia", "Alergia / Ápice Interno", "Auriculoterapia", "auricular", 108, 46, aliases=("Alergia", "Urticaria", "Alergia auricular"), bilateral=False),
]

_BY_CODE: dict[str, dict] = {p["codigo"].upper(): p for p in ATLAS_PONTOS}


def _norm(txt: str) -> str:
    return (
        unicodedata.normalize("NFKD", txt or "")
        .encode("ascii", "ignore")
        .decode()
        .strip()
        .lower()
    )


def _detectar_lateralidade(texto: str, ponto_info: dict | None) -> str:
    t = _norm(texto)
    if re.search(r"\bbilateral\b", t):
        return "bilateral"
    if re.search(r"\((e|esq|esquerda)\)|\b(esquerda|esq\.?)\b", t):
        return "E"
    if re.search(r"\((d|dir|direita)\)|\b(direita|dir\.?)\b", t):
        return "D"
    if ponto_info and not ponto_info.get("bilateral", True):
        return ""
    if ponto_info and ponto_info.get("vista") == "auricular":
        return ""
    return "bilateral"


def _buscar_no_atlas(texto: str) -> dict | None:
    raw = (texto or "").strip()
    if not raw:
        return None
    norm = _norm(raw)
    upper = raw.upper()

    # 1) Prioriza auriculoterapia (evita confundir Aur-Shenmen com C7 Shenmen)
    if "aur-" in norm or "auricul" in norm or "orelha" in norm:
        alvo = re.sub(r"^(aur-|auricular\s+)", "", norm).strip()
        for p in ATLAS_PONTOS:
            if p["vista"] != "auricular":
                continue
            cod_norm = _norm(p["codigo"]).replace("aur-", "").strip()
            if cod_norm and (cod_norm == alvo or cod_norm in norm):
                return p
            for al in p["aliases"]:
                aln = _norm(al)
                if aln and (aln == alvo or aln in norm):
                    return p

    # 2) Match exato por código PT, intl ou alias de código
    for p in ATLAS_PONTOS:
        candidatos = [p["codigo"]]
        if p["intl"]:
            candidatos.append(p["intl"])
        for al in p["aliases"]:
            if re.match(r"^[A-Z]{1,3}-?[A-Z0-9.]+$", al.upper()):
                candidatos.append(al)
        for code in candidatos:
            cu = code.upper()
            if cu.startswith("AUR-"):
                continue
            if re.search(rf"(?<![A-Z0-9]){re.escape(cu)}(?![0-9])", upper):
                return p

    # 3) Match por nome Pinyin / alias textual (mais longos primeiro)
    candidatos_nome: list[tuple[int, dict]] = []
    for p in ATLAS_PONTOS:
        if p["vista"] == "auricular":
            continue
        partes_nome = [x.strip() for x in p["nome"].split("/") if x.strip()]
        for n in partes_nome + p["aliases"]:
            nn = _norm(n)
            if len(nn) >= 4:
                candidatos_nome.append((len(nn), p))
                if nn in norm:
                    return p

    # 4) Fallback regional para pontos Ashi / livres
    regras_regiao = (
        (("lombar", "l1", "l2", "l3", "l4", "l5", "sacro", "sacral", "ciatic", "glute"), ("posterior", 100, 212, True)),
        (("cervic", "nuca", "occipit", "pescoco"), ("posterior", 106, 74, True)),
        (("toracic", "dorsal", "escapul", "interescapul"), ("posterior", 96, 136, True)),
        (("ombro", "trapezi", "deltoid"), ("posterior", 76, 102, True)),
        (("cabeca", "frontal", "temporal", "cefal", "face", "mandib"), ("anterior", 106, 40, True)),
        (("torax", "peito", "esterno", "mama"), ("anterior", 104, 132, True)),
        (("abdom", "umbig", "epigast", "hipogast", "ventre"), ("anterior", 104, 206, True)),
        (("cotovel", "antebraco", "punho", "mao", "dedo"), ("anterior", 48, 204, True)),
        (("quadril", "coxa", "joelho", "patel"), ("anterior", 96, 332, True)),
        (("panturrilha", "gastrocnem", "aquiles"), ("posterior", 98, 386, True)),
        (("perna", "canela", "tornozel", "maleol", "pe "), ("anterior", 96, 420, True)),
        (("auricul", "orelha"), ("auricular", 110, 128, False)),
    )
    for palavras, (vista, x, y, bilat) in regras_regiao:
        if any(w in norm for w in palavras):
            return {
                "codigo": "",
                "intl": "",
                "aliases": [],
                "nome": raw,
                "meridiano": "Personalizado",
                "vista": vista,
                "x": x,
                "y": y,
                "bilateral": bilat,
                "cautela_gestacao": False,
                "_fallback_regional": True,
            }
    return None


def _label_curto(texto: str, info: dict | None) -> str:
    if info and info.get("codigo"):
        cod = info["codigo"]
        if cod == "ASHI-LOMBAR":
            return "Ashi Lomb."
        if cod == "ASHI-CERVICAL":
            return "Ashi Cerv."
        if cod == "ASHI-OMBRO":
            return "Ashi Ombro"
        if cod == "ASHI-JOELHO":
            return "Ashi Joel."
        return cod
    limpo = re.sub(r"\([^)]*\)", "", texto or "").strip()
    if len(limpo) <= 14:
        return limpo or "PT"
    palavras = limpo.split()
    if palavras[0].lower() == "ashi" and len(palavras) > 1:
        return f"Ashi {palavras[1][:7]}."
    return limpo[:14].strip()


def resolver_ponto(
    texto: str,
    funcao: str = "",
    tecnica: str = "",
    origem: str = "ia",
    *,
    aplicado: bool = True,
) -> dict:
    """Converte um ponto textual (ex.: 'Fengchi (GB20)') em objeto completo p/ SVG."""
    raw = (texto or "").strip()
    info = _buscar_no_atlas(raw)
    lat = _detectar_lateralidade(raw, info)
    mapeado = bool(info and not info.get("_fallback_regional"))

    if info:
        vista = info["vista"]
        x = info["x"]
        y = info["y"]
        bilateral = info.get("bilateral", True)
        codigo = info.get("codigo") or ""
        cautela = bool(info.get("cautela_gestacao"))
        nome_exib = info.get("nome") or raw
        if not codigo:
            # regional (ex: Ashi lombares) — preserva texto original
            label = raw
        elif raw:
            label = raw
        else:
            label = f"{codigo} ({nome_exib})"
    else:
        vista, x, y, bilateral, codigo, cautela = "anterior", 120, 155, False, "", False
        label = raw or "Ponto"

    # Se o usuário não especificou lado em ponto bilateral, usa bilateral
    if bilateral and not lat:
        lat = "bilateral"
    # Se ponto é de linha média ou auricular sem lado, garante lat vazia quando não forçada
    if not bilateral and vista != "auricular":
        lat = ""

    return {
        "id": re.sub(r"[^a-z0-9]+", "_", _norm(raw or codigo)).strip("_") or "pt",
        "codigo": codigo or _label_curto(raw, info),
        "short": _label_curto(raw, info),
        "label": label,
        "vista": vista,
        "x": x,
        "y": y,
        "bilateral": bilateral,
        "lat": lat,
        "funcao": funcao or "",
        "tecnica": tecnica or "",
        "origem": origem,
        "aplicado": aplicado,
        "cautela_gestacao": cautela,
        "mapeado": mapeado,
    }


def resolver_pontos_plano(pontos_sugeridos) -> list[dict]:
    """Resolve toda a lista `plano.pontos_sugeridos` evitando IDs duplicados."""
    itens: list[dict] = []
    vistos: dict[str, int] = {}
    for p in pontos_sugeridos or []:
        if isinstance(p, dict):
            texto = str(p.get("ponto", "")).strip()
            funcao = str(p.get("funcao", "")).strip()
            tecnica = str(p.get("tecnica", "")).strip()
        else:
            texto = str(p).strip()
            funcao = ""
            tecnica = ""
        if not texto:
            continue
        item = resolver_ponto(texto, funcao=funcao, tecnica=tecnica, origem="ia", aplicado=True)
        base_id = item["id"]
        n = vistos.get(base_id, 0) + 1
        vistos[base_id] = n
        item["id"] = f"ia_{base_id}" if n == 1 else f"ia_{base_id}_{n}"
        itens.append(item)
    return itens


def formatar_pontos_texto(itens: list[dict]) -> str:
    """Converte itens aplicados no texto salvo em SessionNote.payload['pontos']."""
    partes = []
    for it in itens or []:
        if not it.get("aplicado", True):
            continue
        lbl = (it.get("label") or it.get("codigo") or "").strip()
        if not lbl:
            continue
        lat = (it.get("lat") or "").strip()
        if lat and f"({lat})" not in lbl and lat.lower() not in lbl.lower():
            lbl = f"{lbl} ({lat})"
        partes.append(lbl)
    return ", ".join(partes)


def catalogo_para_js() -> list[dict]:
    """Serializa o atlas para uso no dropdown/busca/guia do frontend."""
    return [
        {
            "codigo": p["codigo"],
            "intl": p["intl"],
            "aliases": p["aliases"],
            "nome": p["nome"],
            "meridiano": p["meridiano"],
            "vista": p["vista"],
            "x": p["x"],
            "y": p["y"],
            "bilateral": p["bilateral"],
            "cautela_gestacao": p["cautela_gestacao"],
        }
        for p in ATLAS_PONTOS
    ]
