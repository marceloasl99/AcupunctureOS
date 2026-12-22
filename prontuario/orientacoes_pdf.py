"""Geração de orientações pós-sessão em PDF (ReportLab)."""

from io import BytesIO

from django.utils import timezone

from core.models import Setting


CUIDADOS_PADRAO = [
    ("agulha", "Evite banho muito quente, sauna ou piscina nas primeiras 2 a 4 horas após a sessão."),
    ("hidratacao", "Beba bastante água ao longo do dia para favorecer a circulação e recuperação."),
    ("repouso", "Prefira atividades leves nas próximas horas; evite esforço físico intenso."),
    ("moxa", "Se houve moxabustão: mantenha a região aquecida e protegida de corrente de ar frio."),
    ("ventosa", "Se houve ventosaterapia: marcas arroxeadas são temporárias (3–7 dias); proteja do frio."),
    ("sinais", "Em caso de tontura, hematoma persistente ou desconforto incomum, entre em contato."),
]


def gerar_orientacoes_pdf(session_note, cuidados_keys=None, texto_livre="", proximo_retorno="") -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    clinica = Setting.get("NOME_CONSULTORIO", "Consultório de Acupuntura") or "Consultório de Acupuntura"
    tel = Setting.get("WHATSAPP_NUMERO", "") or ""
    patient = session_note.patient

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    ml = 20 * mm

    # Cabeçalho
    c.setFillColorRGB(0.12, 0.16, 0.22)
    c.rect(0, h - 32 * mm, w, 32 * mm, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(ml, h - 17 * mm, clinica)
    c.setFont("Helvetica", 10)
    c.drawString(ml, h - 24 * mm, "Orientações pós-sessão de acupuntura")
    if tel:
        c.drawRightString(w - ml, h - 24 * mm, f"WhatsApp: {tel}")

    c.setFillColorRGB(0.1, 0.1, 0.1)
    y = h - 46 * mm
    c.setFont("Helvetica-Bold", 11)
    c.drawString(ml, y, f"Paciente: {patient.nome}")
    c.setFont("Helvetica", 10)
    c.drawRightString(w - ml, y, f"Sessão: {session_note.data.strftime('%d/%m/%Y')}")
    y -= 10 * mm

    c.setStrokeColorRGB(0.85, 0.87, 0.90)
    c.line(ml, y, w - ml, y)
    y -= 10 * mm

    # Lista de cuidados
    c.setFont("Helvetica-Bold", 12)
    c.drawString(ml, y, "Cuidados recomendados")
    y -= 8 * mm

    selecionados = set(cuidados_keys) if cuidados_keys else {k for k, _ in CUIDADOS_PADRAO}
    c.setFont("Helvetica", 10)
    for key, texto in CUIDADOS_PADRAO:
        if key not in selecionados:
            continue
        # quebra simples em ~88 caracteres
        linhas = [texto[i : i + 88] for i in range(0, len(texto), 88)]
        c.drawString(ml + 2 * mm, y, "•")
        for idx, ln in enumerate(linhas):
            c.drawString(ml + 7 * mm, y, ln)
            y -= 5.5 * mm
        y -= 2 * mm

    # Observações personalizadas
    if texto_livre.strip():
        y -= 6 * mm
        c.setFont("Helvetica-Bold", 12)
        c.drawString(ml, y, "Recomendações personalizadas")
        y -= 8 * mm
        c.setFont("Helvetica", 10)
        for parag in texto_livre.strip().splitlines():
            if not parag.strip():
                y -= 4 * mm
                continue
            for i in range(0, len(parag), 90):
                c.drawString(ml + 2 * mm, y, parag[i : i + 90])
                y -= 5.5 * mm
                if y < 35 * mm:
                    c.showPage()
                    y = h - 25 * mm
                    c.setFont("Helvetica", 10)

    if proximo_retorno.strip():
        y -= 8 * mm
        c.setFillColorRGB(0.94, 0.96, 1)
        c.roundRect(ml, y - 8 * mm, w - 2 * ml, 14 * mm, 3 * mm, stroke=0, fill=1)
        c.setFillColorRGB(0.15, 0.25, 0.55)
        c.setFont("Helvetica-Bold", 10.5)
        c.drawString(ml + 5 * mm, y - 3 * mm, f"Próximo retorno sugerido: {proximo_retorno.strip()}")

    # Rodapé
    c.setFillColorRGB(0.45, 0.45, 0.45)
    c.setFont("Helvetica", 8)
    c.drawString(ml, 15 * mm, f"Emitido em {timezone.localtime():%d/%m/%Y %H:%M} — {clinica}")
    c.drawRightString(w - ml, 15 * mm, "Em caso de dúvidas, responda pelo WhatsApp do consultório.")

    c.showPage()
    c.save()
    return buf.getvalue()
