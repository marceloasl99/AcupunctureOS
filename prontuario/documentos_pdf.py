"""Geração de documentos clínicos em PDF (ReportLab):
- Declaração de comparecimento à sessão de acupuntura
- Prontuário completo do paciente (dossiê consolidado)
"""

from io import BytesIO

from django.utils import timezone

from core.models import Setting
from fiscal.config_fiscal import prestador


def _wrap_lines(texto: str, width: int = 92) -> list[str]:
    out = []
    for parag in (texto or "").splitlines():
        if not parag.strip():
            out.append("")
            continue
        palavras = parag.split()
        linha = ""
        for pal in palavras:
            if len(linha) + len(pal) + 1 <= width:
                linha = f"{linha} {pal}".strip()
            else:
                if linha:
                    out.append(linha)
                linha = pal
        if linha:
            out.append(linha)
    return out


def gerar_declaracao_pdf(note) -> bytes:
    """Declaração formal de comparecimento para apresentação no trabalho/escola."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    p = prestador()
    clinica = Setting.get("NOME_CONSULTORIO", "Consultório de Acupuntura") or "Consultório de Acupuntura"
    patient = note.patient
    appt = note.appointment

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    ml = 22 * mm

    # Faixa topo
    c.setFillColorRGB(0.06, 0.46, 0.43)
    c.rect(0, h - 30 * mm, w, 30 * mm, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(ml, h - 16 * mm, clinica)
    c.setFont("Helvetica", 9.5)
    sub = " · ".join(x for x in [p.get("documento"), p.get("telefone"), p.get("email")] if x)
    if sub:
        c.drawString(ml, h - 23 * mm, sub)

    c.setFillColorRGB(0.1, 0.1, 0.1)
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(w / 2, h - 62 * mm, "DECLARAÇÃO DE COMPARECIMENTO")

    horario_txt = ""
    if appt:
        ini = timezone.localtime(appt.inicio).strftime("%H:%M")
        fim = timezone.localtime(appt.fim).strftime("%H:%M")
        horario_txt = f", no horário das {ini} às {fim}"

    doc_txt = f" (CPF/CNPJ: {patient.documento})" if patient.documento else ""
    corpo = (
        f"Declaro, para os devidos fins, que o(a) paciente {patient.nome}{doc_txt} "
        f"compareceu a atendimento de acupuntura neste consultório na data de "
        f"{note.data:%d/%m/%Y}{horario_txt}."
    )

    y = h - 90 * mm
    c.setFont("Helvetica", 12)
    for ln in _wrap_lines(corpo, 74):
        c.drawString(ml, y, ln)
        y -= 7.5 * mm

    if p.get("endereco"):
        y -= 10 * mm
        c.setFont("Helvetica", 10)
        c.setFillColorRGB(0.35, 0.35, 0.35)
        c.drawString(ml, y, f"Local: {p['endereco']}")
        c.setFillColorRGB(0.1, 0.1, 0.1)

    y = 75 * mm
    c.setFont("Helvetica", 11)
    c.drawString(ml, y, f"Emitido em {timezone.localtime():%d/%m/%Y às %H:%M}.")

    c.line(w / 2 - 40 * mm, 42 * mm, w / 2 + 40 * mm, 42 * mm)
    c.setFont("Helvetica", 10)
    c.drawCentredString(w / 2, 36 * mm, p.get("nome") or clinica)
    if p.get("documento"):
        c.setFont("Helvetica", 8.5)
        c.drawCentredString(w / 2, 31 * mm, p["documento"])

    c.showPage()
    c.save()
    return buf.getvalue()


def gerar_prontuario_completo_pdf(patient) -> bytes:
    """Exporta dossiê completo do prontuário do paciente em PDF."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    clinica = Setting.get("NOME_CONSULTORIO", "Consultório de Acupuntura") or "Consultório de Acupuntura"
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    ml = 18 * mm
    y = h - 22 * mm

    def nova_pagina():
        nonlocal y
        c.showPage()
        y = h - 20 * mm

    def check_space(needed=18 * mm):
        if y < needed:
            nova_pagina()

    def write_heading(txt):
        nonlocal y
        check_space(26 * mm)
        y -= 4 * mm
        c.setFillColorRGB(0.06, 0.46, 0.43)
        c.setFont("Helvetica-Bold", 11.5)
        c.drawString(ml, y, txt)
        y -= 2 * mm
        c.setStrokeColorRGB(0.8, 0.85, 0.85)
        c.line(ml, y, w - ml, y)
        y -= 5 * mm
        c.setFillColorRGB(0.1, 0.1, 0.1)

    def write_text(txt, font="Helvetica", size=9.2, step=4.6 * mm, max_chars=96):
        nonlocal y
        c.setFont(font, size)
        for ln in _wrap_lines(txt, max_chars):
            check_space(16 * mm)
            c.drawString(ml, y, ln)
            y -= step

    # Cabeçalho
    c.setFillColorRGB(0.12, 0.16, 0.22)
    c.rect(0, h - 26 * mm, w, 26 * mm, stroke=0, fill=1)
    c.setFillColorRGB(1, 1, 1)
    c.setFont("Helvetica-Bold", 14)
    c.drawString(ml, h - 13 * mm, f"PRONTUÁRIO — {patient.nome} ({patient.codigo})")
    c.setFont("Helvetica", 9)
    c.drawString(ml, h - 20 * mm, f"{clinica} · Gerado em {timezone.localtime():%d/%m/%Y %H:%M}")
    c.setFillColorRGB(0.1, 0.1, 0.1)
    y = h - 34 * mm

    # Dados cadastrais
    write_heading("1. Identificação e Segurança")
    linhas_id = [
        f"Telefone: {patient.telefone or '—'} | E-mail: {patient.email or '—'}",
        f"Nascimento: {patient.nascimento.strftime('%d/%m/%Y') if patient.nascimento else '—'} | Sexo: {patient.get_sexo_display() or '—'} | CPF/CNPJ: {patient.documento or '—'}",
        f"Endereço: {patient.endereco_completo or '—'}",
    ]
    for ln in linhas_id:
        write_text(ln)
    if patient.alertas_seguranca:
        write_text("ALERTAS DE SEGURANÇA: " + " ; ".join(patient.alertas_seguranca), font="Helvetica-Bold", size=9)
    if patient.observacoes:
        write_text(f"Observações: {patient.observacoes}")

    # Consentimentos
    write_heading("2. Consentimentos LGPD")
    consents = list(patient.consents.all())
    if consents:
        for cs in consents:
            status = "VIGENTE" if cs.vigente else f"REVOGADO em {cs.revogado_em:%d/%m/%Y}"
            write_text(f"• {cs.get_tipo_display()} — aceito em {cs.aceito_em:%d/%m/%Y %H:%M} ({status})")
    else:
        write_text("Nenhum consentimento registrado.")

    # Anamneses
    write_heading("3. Anamneses")
    anamneses = list(patient.anamneses.order_by("-versao"))
    if anamneses:
        for an in anamneses:
            write_text(f"v{an.versao} ({an.get_tipo_display()} — {an.get_status_display()}) — {an.criado_em:%d/%m/%Y}", font="Helvetica-Bold")
            if an.transcricao:
                write_text(f"Transcrição/notas: {an.transcricao[:600]}")
            y -= 2 * mm
    else:
        write_text("Nenhuma anamnese registrada.")

    # Planos
    write_heading("4. Planos de Tratamento")
    planos = list(patient.planos.order_by("-versao"))
    if planos:
        for pl in planos:
            aprov = f" — aprovado em {pl.aprovado_em:%d/%m/%Y}" if pl.aprovado_em else ""
            write_text(f"Plano v{pl.versao} ({pl.get_status_display()}){aprov}", font="Helvetica-Bold")
            if pl.hipotese:
                write_text(f"Hipóteses MTC: {pl.hipotese}")
            if pl.principio_terapeutico:
                write_text(f"Princípio: {pl.principio_terapeutico}")
            y -= 2 * mm
    else:
        write_text("Nenhum plano registrado.")

    # Evoluções
    write_heading("5. Evoluções por Sessão")
    sessoes = list(patient.sessoes.order_by("-data", "-criado_em"))
    if sessoes:
        for sn in sessoes:
            p_ = sn.payload or {}
            eva_txt = f" | EVA: {sn.eva_dor}/10" if sn.eva_dor is not None else ""
            write_text(f"Sessão {sn.data:%d/%m/%Y} ({sn.get_status_display()}){eva_txt}", font="Helvetica-Bold")
            if p_.get("pontos"):
                write_text("Pontos: " + ", ".join(p_["pontos"]))
            if p_.get("tecnicas"):
                write_text("Técnicas: " + ", ".join(p_["tecnicas"]))
            mtc = p_.get("mtc") or {}
            mtc_parts = []
            if mtc.get("lingua_corpo"):
                mtc_parts.append("Língua: " + ", ".join(mtc["lingua_corpo"]))
            if mtc.get("lingua_saburra"):
                mtc_parts.append("Saburra: " + ", ".join(mtc["lingua_saburra"]))
            if mtc.get("pulso"):
                mtc_parts.append("Pulso: " + ", ".join(mtc["pulso"]))
            if mtc_parts:
                write_text("MTC: " + " | ".join(mtc_parts))
            if p_.get("subjetivo"):
                write_text("Subjetivo: " + str(p_["subjetivo"]))
            if p_.get("avaliacao"):
                write_text("Avaliação: " + str(p_["avaliacao"]))
            if p_.get("plano"):
                write_text("Orientações: " + str(p_["plano"]))
            y -= 3 * mm
    else:
        write_text("Nenhuma evolução registrada.")

    c.showPage()
    c.save()
    return buf.getvalue()
