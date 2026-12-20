"""Geração de PDF do recibo de serviço."""

from io import BytesIO

from .config_fiscal import pix, pix_payload, prestador


def _fmt(valor):
    return f"R$ {float(valor):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _draw_qr_pix(c, payload, x, y_top, size=None):
    """Desenha o QR PIX vetorialmente (sem imagem) no canvas."""
    import segno
    from reportlab.lib.units import mm

    if size is None:
        size = 30 * mm

    qr = segno.make(payload, error="m")
    matrix = qr.matrix
    dim = len(matrix)
    mod = size / dim
    c.setFillColorRGB(0, 0, 0)
    # fundo branco da área do QR (quiet zone) — módulos escuros por cima
    c.setFillColorRGB(1, 1, 1)
    q = 4 * mod
    c.rect(x - q, y_top - size - q, size + 2 * q, size + 2 * q, stroke=0, fill=1)
    c.setFillColorRGB(0, 0, 0)
    for row, linha in enumerate(matrix):
        for col, dark in enumerate(linha):
            if dark:
                c.rect(
                    x + col * mod,
                    y_top - (row + 1) * mod,
                    mod,
                    mod,
                    stroke=0,
                    fill=1,
                )


def gerar_recibo_pdf(doc) -> bytes:
    """Gera o PDF do recibo a partir de um DocumentoFiscal."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    p = prestador()
    patient = doc.patient
    tomador = patient.nome_fiscal or patient.nome
    doc_tomador = patient.documento or "—"
    endereco_t = ", ".join(
        x for x in [patient.endereco, patient.numero, patient.bairro,
                    patient.cidade, patient.uf] if x
    ) or "—"

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    ml = 20 * mm

    # --- Cabeçalho do prestador ---
    c.setFont("Helvetica-Bold", 14)
    c.drawString(ml, h - 25 * mm, p["nome"])
    c.setFont("Helvetica", 9)
    y = h - 32 * mm
    if p["documento"]:
        c.drawString(ml, y, f"CNPJ/CPF: {p['documento']}")
        y -= 5 * mm
    if p["endereco"]:
        c.drawString(ml, y, p["endereco"])
        y -= 5 * mm
    if p["inscricao"]:
        c.drawString(ml, y, f"Inscrição municipal: {p['inscricao']}")
        y -= 5 * mm
    if p["email"] or p["telefone"]:
        c.drawString(ml, y, f"{' '.join(x for x in [p['email'], p['telefone']] if x)}")

    # --- Título ---
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(w / 2, h - 60 * mm, "RECIBO")
    c.setFont("Helvetica", 10)
    c.drawCentredString(w / 2, h - 67 * mm, f"Nº {doc.numero}  ·  Série {doc.serie or '1'}")

    # --- Linha divisória ---
    c.line(ml, h - 72 * mm, w - ml, h - 72 * mm)

    # --- Corpo ---
    y = h - 82 * mm
    c.setFont("Helvetica-Bold", 10)
    c.drawString(ml, y, "Recebi de:")
    y -= 6 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(ml + 5 * mm, y, tomador)
    y -= 5 * mm
    c.setFont("Helvetica", 9)
    c.drawString(ml + 5 * mm, y, f"CPF/CNPJ: {doc_tomador}")
    y -= 5 * mm
    c.drawString(ml + 5 * mm, y, f"Endereço: {endereco_t}")

    y -= 12 * mm
    c.setFont("Helvetica-Bold", 10)
    c.drawString(ml, y, "A quantia de:")
    y -= 7 * mm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(ml + 5 * mm, y, _fmt(doc.valor_servico))
    y -= 8 * mm
    c.setFont("Helvetica", 10)
    c.drawString(ml, y, "Referente a:")
    y -= 6 * mm
    # quebra de texto da discriminação
    discr = doc.discriminacao or "Serviços de acupuntura"
    for i in range(0, len(discr), 90):
        c.drawString(ml + 5 * mm, y, discr[i : i + 90])
        y -= 5 * mm

    # --- ISS (informativo) ---
    if doc.valor_iss:
        y -= 6 * mm
        c.setFont("Helvetica", 8)
        c.drawString(
            ml, y,
            f"ISS retido/devido: {_fmt(doc.valor_iss)} "
            f"({doc.aliquota_iss}% sobre o serviço) — recolhimento pela prefeitura.",
        )

    # --- PIX (QR Copia e Cola) — lateral direita, ao lado dos dados do pagador ---
    p_pix = pix()
    payload = pix_payload(doc.valor_servico)
    if payload:
        qr_size = 34 * mm
        qr_x = w - ml - qr_size
        qr_top = h - 82 * mm  # alinhado ao início do corpo
        _draw_qr_pix(c, payload, qr_x, qr_top, qr_size)
        c.setFont("Helvetica-Bold", 8)
        c.drawRightString(w - ml, qr_top - qr_size - 4 * mm, "Pague com PIX")
        c.setFont("Helvetica", 7.5)
        ly = qr_top - qr_size - 9 * mm
        if p_pix["nome"]:
            c.drawRightString(w - ml, ly, f"Favorecido: {p_pix['nome'][:44]}")
            ly -= 4 * mm
        if p_pix["banco"]:
            c.drawRightString(w - ml, ly, f"Banco: {p_pix['banco'][:44]}")
            ly -= 4 * mm
        if p["documento"]:
            c.drawRightString(w - ml, ly, f"CNPJ/CPF: {p['documento']}")
            ly -= 4 * mm
        c.setFont("Helvetica", 6.5)
        c.setFillGray(0.35)
        c.drawRightString(w - ml, ly, f"Chave: {p_pix['chave'][:52]}")
        c.setFillGray(0)

    # --- Data e assinatura ---
    y = 45 * mm
    c.setFont("Helvetica", 10)
    data = (doc.emitido_em or doc.criado_em).strftime("%d/%m/%Y") if (doc.emitido_em or doc.criado_em) else ""
    c.drawString(ml, y, f"Data: {data}")
    c.line(w / 2 + 20 * mm, 25 * mm, w - ml, 25 * mm)
    c.drawCentredString(w / 2 + 20 * mm + (w - ml - (w / 2 + 20 * mm)) / 2, 18 * mm,
                        "Assinatura do prestador")

    c.showPage()
    c.save()
    return buf.getvalue()
