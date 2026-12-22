import io
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from financeiro.models import Transaction
from financeiro.views import _periodo
from pacientes.models import Patient

from . import config_fiscal as cfg
from .models import DocumentoFiscal


def _contexto(request):
    from django.core.paginator import Paginator

    docs_qs = DocumentoFiscal.objects.select_related("patient", "transaction")
    docs = Paginator(docs_qs, 25).get_page(request.GET.get("page"))
    # transações de entrada efetivadas que ainda não têm documento fiscal
    com_doc = DocumentoFiscal.objects.exclude(transaction__isnull=True).values_list(
        "transaction_id", flat=True
    )
    elegiveis_qs = (
        Transaction.objects.filter(tipo="entrada", status="efetivado", valor__gt=0)
        .exclude(pk__in=com_doc)
        .select_related("patient")
        .order_by("-data")
    )
    elegiveis = Paginator(elegiveis_qs, 20).get_page(request.GET.get("page_el"))
    return {
        "docs": docs,
        "elegiveis": elegiveis,
        "docs_page": docs,
        "elegiveis_page": elegiveis,
        "pacientes": Patient.objects.filter(ativo=True).order_by("nome"),
        "config": {
            "regime": cfg.regime(),
            "prestador": cfg.prestador(),
            "aliquota": cfg.aliquota_iss(),
            "codigo_servico": cfg.codigo_servico(),
            "email_ok": cfg.email_configurado(),
            "proximo_recibo": cfg.cfg("PROX_RECIBO", "0"),
            "proximo_nfse": cfg.cfg("PROX_NFSE", "0"),
        },
    }


@login_required
def fiscal_dashboard(request):
    if request.method == "POST" and request.POST.get("acao") == "emitir_manual":
        return _emitir_manual(request)
    return render(request, "fiscal/list.html", _contexto(request))


@login_required
def contabil(request):
    """Resumo contábil: livro caixa, balancete e fluxo de caixa do banco."""
    primeiro, proximo, mes_ant, mes_prox = _periodo(request.GET.get("mes"))
    qs = (
        Transaction.objects.filter(
            data__gte=primeiro, data__lt=proximo, status="efetivado"
        )
        .select_related("patient")
        .order_by("data", "criado_em")
    )

    # livro caixa: saldo corrido
    ent_ant = Transaction.objects.filter(
        data__lt=primeiro, status="efetivado", tipo="entrada"
    ).aggregate(t=Sum("valor"))["t"] or 0
    sai_ant = Transaction.objects.filter(
        data__lt=primeiro, status="efetivado", tipo="saida"
    ).aggregate(t=Sum("valor"))["t"] or 0
    saldo = ent_ant - sai_ant

    livro = []
    tot_ent = tot_sai = Decimal("0")
    contas = {}  # conta -> {ent, sai, label}
    for t in qs:
        if t.tipo == "entrada":
            saldo += t.valor
            tot_ent += t.valor
            ent_c, sai_c = t.valor, Decimal("0")
        else:
            saldo -= t.valor
            tot_sai += t.valor
            ent_c, sai_c = Decimal("0"), t.valor
        livro.append({
            "t": t, "debito": sai_c, "credito": ent_c, "saldo": saldo,
        })
        c = contas.setdefault(t.conta or "sem_conta", {"ent": Decimal("0"), "sai": Decimal("0")})
        c["ent"] += ent_c
        c["sai"] += sai_c

    balancete = sorted(
        (
            {
                "conta": k,
                "label": dict(Transaction.PLANO_CONTAS).get(k, "Sem conta definida"),
                "ent": v["ent"], "sai": v["sai"], "saldo": v["ent"] - v["sai"],
            }
            for k, v in contas.items()
        ),
        key=lambda x: -abs(x["saldo"]),
    )

    return render(request, "fiscal/contabil.html", {
        "livro": livro,
        "balancete": balancete,
        "mes": primeiro.strftime("%Y-%m"),
        "mes_ant": mes_ant,
        "mes_prox": mes_prox,
        "saldo_inicial": ent_ant - sai_ant,
        "tot_ent": tot_ent,
        "tot_sai": tot_sai,
        "saldo_final": saldo,
        "qtd_lanc": len(livro),
        "contas_rec": [
            c for c in Transaction.PLANO_CONTAS
            if c[0].startswith(("receita", "rendimento"))
        ],
        "contas_desp": [
            c for c in Transaction.PLANO_CONTAS
            if not c[0].startswith(("receita", "rendimento"))
        ],
    })


@login_required
def contabil_csv(request):
    """Exporta Livro Caixa ou Balancete do mês em CSV (UTF-8 BOM, separador ';')."""
    import csv

    tipo = request.GET.get("tipo", "livro")
    primeiro, proximo, _, _ = _periodo(request.GET.get("mes"))
    mes_str = primeiro.strftime("%Y-%m")
    qs = (
        Transaction.objects.filter(
            data__gte=primeiro, data__lt=proximo, status="efetivado"
        )
        .select_related("patient")
        .order_by("data", "criado_em")
    )

    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    nome_arq = f"acuos-{'balancete' if tipo == 'balancete' else 'livro-caixa'}-{mes_str}.csv"
    resp["Content-Disposition"] = f'attachment; filename="{nome_arq}"'
    resp.write("\ufeff")  # BOM para acentos no Excel
    w = csv.writer(resp, delimiter=";")

    def _fmt(val):
        return f"{Decimal(val or 0):.2f}".replace(".", ",")

    if tipo == "balancete":
        contas = {}
        for t in qs:
            c = contas.setdefault(
                t.conta or "sem_conta", {"ent": Decimal("0"), "sai": Decimal("0")}
            )
            if t.tipo == "entrada":
                c["ent"] += t.valor
            else:
                c["sai"] += t.valor
        w.writerow(["Conta", "Label", "Entradas (R$)", "Saidas (R$)", "Saldo (R$)"])
        plano_dict = dict(Transaction.PLANO_CONTAS)
        for k, v in sorted(contas.items(), key=lambda item: -abs(item[1]["ent"] - item[1]["sai"])):
            w.writerow([
                k,
                plano_dict.get(k, "Sem conta definida"),
                _fmt(v["ent"]),
                _fmt(v["sai"]),
                _fmt(v["ent"] - v["sai"]),
            ])
        return resp

    ent_ant = Transaction.objects.filter(
        data__lt=primeiro, status="efetivado", tipo="entrada"
    ).aggregate(t=Sum("valor"))["t"] or Decimal("0")
    sai_ant = Transaction.objects.filter(
        data__lt=primeiro, status="efetivado", tipo="saida"
    ).aggregate(t=Sum("valor"))["t"] or Decimal("0")
    saldo = ent_ant - sai_ant

    w.writerow([
        "Data", "Tipo", "Categoria", "Conta contabil", "Historico",
        "Paciente", "Metodo", "Debito (R$)", "Credito (R$)",
        "Taxa (R$)", "Imposto (R$)", "Saldo corrido (R$)",
    ])
    for t in qs:
        if t.tipo == "entrada":
            saldo += t.valor
            debito, credito = Decimal("0"), t.valor
        else:
            saldo -= t.valor
            debito, credito = t.valor, Decimal("0")
        w.writerow([
            t.data.strftime("%d/%m/%Y"),
            t.get_tipo_display(),
            t.get_categoria_display_custom(),
            t.get_conta_display_custom(),
            t.descricao or "",
            t.patient.nome if t.patient else "",
            t.get_metodo_display(),
            _fmt(debito),
            _fmt(credito),
            _fmt(t.taxa),
            _fmt(t.imposto),
            _fmt(saldo),
        ])
    return resp


@login_required
def reconta(request, pk):
    """Recategoriza a conta contábil de uma transação (select inline no livro caixa)."""
    tx = get_object_or_404(Transaction, pk=pk)
    if request.method == "POST":
        conta = request.POST.get("conta", "")
        validas = {c for c, _ in Transaction.PLANO_CONTAS}
        tx.conta = conta if conta in validas else ""
        if not tx.conta:
            tx.conta = Transaction.CONTA_POR_CATEGORIA.get(tx.tipo, {}).get(
                tx.categoria, ""
            )
        tx.save(update_fields=["conta"])
        messages.success(request, "Conta contábil atualizada.")
    mes = request.GET.get("mes") or request.POST.get("mes") or ""
    url = reverse("fiscal_contabil")
    if mes:
        url += f"?mes={mes}"
    return redirect(url)


def _parse_valor(valor):
    """Aceita '150,00' ou '150.00' → Decimal."""
    try:
        return Decimal(str(valor).strip().replace(".", "").replace(",", ".")
                       if "," in str(valor) else str(valor))
    except Exception:
        return None


def _dados_basicos(patient, valor, descricao):
    aliquota = Decimal(str(cfg.aliquota_iss()))
    valor_dec = _parse_valor(valor) or Decimal("0")
    return {
        "discriminacao": descricao or "Serviços de acupuntura",
        "valor_servico": valor_dec,
        "aliquota_iss": aliquota,
        "valor_iss": (valor_dec * aliquota / 100).quantize(Decimal("0.01")),
    }


def _criar_doc(request, patient, transaction, tipo, valor, descricao):
    if tipo == "recibo":
        numero = cfg.proximo_numero("PROX_RECIBO", "REC")
        serie = "1"
    else:
        numero = cfg.proximo_numero("PROX_NFSE", "NFSE")
        serie = cfg.cfg("SERIE_RPS", "1") or "1"

    base = _dados_basicos(patient, valor, descricao)
    doc = DocumentoFiscal.objects.create(
        patient=patient,
        transaction=transaction,
        tipo=tipo,
        numero=numero,
        serie=serie,
        status="rascunho",
        **base,
    )

    if tipo == "recibo":
        from .pdf import gerar_recibo_pdf

        pdf_bytes = gerar_recibo_pdf(doc)
        doc.pdf.save(f"recibo_{numero}.pdf", io.BytesIO(pdf_bytes), save=True)
        doc.status = "emitido"
        doc.emitido_em = timezone.now()
        doc.save(update_fields=["status", "emitido_em"])
        messages.success(request, f"Recibo {numero} emitido.")
    else:
        # NFS-e: prepara os dados fiscais; emissão real depende de credencial
        # do webservice da prefeitura (ver Configuração → NFS-e)
        doc.payload = {
            "prestador": cfg.prestador(),
            "regime": cfg.regime(),
            "codigo_servico": cfg.codigo_servico(),
            "tomador": {
                "nome": patient.nome_fiscal or patient.nome,
                "documento": patient.documento,
                "endereco": patient.endereco,
                "numero": patient.numero,
                "bairro": patient.bairro,
                "cidade": patient.cidade,
                "uf": patient.uf,
                "email": patient.email,
            },
            "valor_servico": str(doc.valor_servico),
            "aliquota_iss": str(doc.aliquota_iss),
            "valor_iss": str(doc.valor_iss),
            "serie_rps": serie,
            "instrucoes": (
                "Emitir no portal nacional (gov.br/nfse) ou webservice da "
                "Prefeitura de SP usando estes dados. Ao emitir, use este número "
                "e marque o documento como emitido."
            ),
        }
        doc.save(update_fields=["payload"])
        messages.info(
            request,
            f"Rascunho de NFS-e {numero} criado — emita no portal e depois "
            "marque como emitida.",
        )
    return doc


def _emitir_manual(request):
    patient = get_object_or_404(Patient, pk=request.POST.get("patient"))
    valor = request.POST.get("valor", "0")
    descricao = request.POST.get("descricao", "").strip()
    tipo = request.POST.get("tipo", "recibo")
    if tipo not in ("recibo", "nfse"):
        tipo = "recibo"
    if _parse_valor(valor) is None:
        messages.error(request, "Valor inválido.")
        return redirect("fiscal_dashboard")
    doc = _criar_doc(request, patient, None, tipo, valor, descricao)
    return redirect("fiscal_dashboard")


@login_required
def doc_emitir(request):
    """Emite documento a partir de uma transação financeira."""
    if request.method != "POST":
        return redirect("fiscal_dashboard")
    transacao = get_object_or_404(Transaction, pk=request.POST.get("transaction"))
    patient = transacao.patient
    if not patient:
        messages.error(request, "Transação sem paciente vinculado.")
        return redirect("fiscal_dashboard")
    descricao = request.POST.get("descricao", "").strip() or transacao.descricao
    tipo = request.POST.get("tipo", "recibo")
    if tipo not in ("recibo", "nfse"):
        tipo = "recibo"
    existente = (
        DocumentoFiscal.objects.filter(transaction=transacao, tipo=tipo)
        .exclude(status="cancelado")
        .first()
    )
    if existente:
        messages.warning(
            request,
            f"Já existe {existente.get_tipo_display()} {existente.numero} "
            f"({existente.get_status_display()}) vinculado a esta transação.",
        )
        return redirect("fiscal_dashboard")
    _criar_doc(request, patient, transacao, tipo, transacao.valor, descricao)
    return redirect("fiscal_dashboard")


@login_required
def doc_download(request, pk):
    doc = get_object_or_404(DocumentoFiscal, pk=pk)
    if doc.pdf:
        return FileResponse(doc.pdf.open("rb"), filename=f"{doc.numero}.pdf")
    if doc.tipo == "nfse":
        import json

        resp = HttpResponse(json.dumps(doc.payload, ensure_ascii=False, indent=2),
                            content_type="application/json")
        resp["Content-Disposition"] = f'attachment; filename="{doc.numero}.json"'
        return resp
    messages.error(request, "Documento sem PDF gerado.")
    return redirect("fiscal_dashboard")


@login_required
def doc_email(request, pk):
    doc = get_object_or_404(DocumentoFiscal, pk=pk)
    if request.method != "POST":
        return redirect("fiscal_dashboard")
    destino = request.POST.get("email", "").strip() or doc.patient.email or ""
    if not doc.pdf:
        messages.error(request, "Gere o PDF antes de enviar.")
        return redirect("fiscal_dashboard")
    pdf_bytes = doc.pdf.open("rb").read()
    corpo = (
        f"Olá, {doc.patient.nome}!\n\n"
        f"Segue em anexo o {doc.get_tipo_display().lower()} {doc.numero} "
        f"no valor de R$ {doc.valor_servico} referente a {doc.discriminacao}.\n\n"
        "Atenciosamente."
    )
    ok, detalhe = cfg.enviar_email(
        destino,
        f"{doc.get_tipo_display()} {doc.numero} — {cfg.prestador()['nome']}",
        corpo,
        f"{doc.numero}.pdf",
        pdf_bytes,
    )
    if ok:
        doc.email_destino = destino
        doc.email_enviado_em = timezone.now()
        doc.save(update_fields=["email_destino", "email_enviado_em"])
        messages.success(request, f"Documento enviado para {destino}.")
    else:
        messages.error(request, f"Falha no envio: {detalhe}")
    return redirect("fiscal_dashboard")


@login_required
def doc_marcar_emitida(request, pk):
    """Registra a emissão da NFS-e feita no Emissor Nacional/portal.

    Recebe numero_oficial, chave_acesso, codigo_verificacao e
    data_emissao do formulário — são os dados que aparecem na nota.
    """
    doc = get_object_or_404(DocumentoFiscal, pk=pk)
    if request.method != "POST" or doc.tipo != "nfse" or doc.status != "rascunho":
        return redirect("fiscal_dashboard")
    doc.status = "emitido"
    doc.emitido_em = timezone.now()
    doc.numero_oficial = request.POST.get("numero_oficial", "").strip()[:30]
    doc.chave_acesso = request.POST.get("chave_acesso", "").strip()[:60]
    doc.codigo_verificacao = request.POST.get("codigo_verificacao", "").strip()[:30]
    data_emissao = request.POST.get("data_emissao", "").strip()
    if data_emissao:
        from datetime import date

        try:
            doc.data_emissao_nfse = date.fromisoformat(data_emissao)
        except ValueError:
            pass
    doc.save()
    messages.success(
        request,
        f"NFS-e {doc.numero} registrada como emitida"
        + (f" (nº {doc.numero_oficial})." if doc.numero_oficial else "."),
    )
    return redirect("fiscal_dashboard")


@login_required
def doc_cancelar(request, pk):
    """Cancelamento.

    - Recibo ou rascunho: cancela direto no sistema.
    - NFS-e emitida: marca 'cancelamento_solicitado' — o cancelamento
      real é feito no Emissor Nacional (gov.br/nfse) e depois confirmado aqui.
    """
    doc = get_object_or_404(DocumentoFiscal, pk=pk)
    if request.method != "POST" or doc.status in ("cancelado", "cancelamento_solicitado"):
        return redirect("fiscal_dashboard")
    if doc.tipo == "nfse" and doc.status == "emitido":
        doc.status = "cancelamento_solicitado"
        doc.motivo_cancelamento = request.POST.get("motivo", "").strip()[:300]
        doc.save(update_fields=["status", "motivo_cancelamento"])
        messages.warning(
            request,
            f"Cancelamento de {doc.numero} solicitado no sistema. Agora cancele "
            "a nota no Emissor Nacional (gov.br/nfse → Consultar/Cancelar) e "
            "depois clique em 'Confirmar cancelamento'.",
        )
    else:
        doc.status = "cancelado"
        doc.cancelado_em = timezone.now()
        doc.motivo_cancelamento = request.POST.get("motivo", "").strip()[:300]
        doc.save(update_fields=["status", "cancelado_em", "motivo_cancelamento"])
        messages.success(request, f"Documento {doc.numero} cancelado.")
    return redirect("fiscal_dashboard")


@login_required
def doc_confirmar_cancelamento(request, pk):
    """Confirma que o cancelamento foi feito no portal da prefeitura."""
    doc = get_object_or_404(DocumentoFiscal, pk=pk)
    if request.method == "POST" and doc.status == "cancelamento_solicitado":
        doc.status = "cancelado"
        doc.cancelado_em = timezone.now()
        doc.save(update_fields=["status", "cancelado_em"])
        messages.success(request, f"Cancelamento de {doc.numero} confirmado.")
    return redirect("fiscal_dashboard")


@login_required
def fiscal_config(request):
    if request.method == "POST":
        from core.models import Setting

        campos = [
            "REGIME", "CNPJ_CPF", "ENDERECO", "INSCRICAO_MUNICIPAL",
            "EMAIL", "TELEFONE", "PIX_CHAVE", "PIX_NOME", "PIX_CIDADE", "PIX_BANCO",
            "CODIGO_SERVICO", "ALIQ_ISS", "SERIE_RPS",
        ]
        for c in campos:
            key = c.lower()
            if key in request.POST:
                valor = request.POST.get(key, "").strip()
                Setting.set(f"FISCAL_{c}", valor, descricao=f"Fiscal {c}")
        # SMTP para envio de documentos por e-mail
        for c in ["EMAIL_HOST", "EMAIL_PORT", "EMAIL_HOST_USER",
                  "EMAIL_FROM", "EMAIL_USE_TLS"]:
            key = c.lower()
            if key in request.POST:
                valor = request.POST.get(key, "").strip()
                Setting.set(c, valor, descricao=f"SMTP {c}")
        if "email_host_password" in request.POST:
            senha = request.POST.get("email_host_password", "").strip()
            if senha:
                Setting.set(
                    "EMAIL_HOST_PASSWORD", senha,
                    descricao="SMTP EMAIL_HOST_PASSWORD", sensivel=True,
                )
        messages.success(request, "Configuração fiscal salva.")
        return redirect("fiscal_config")

    return render(
        request,
        "fiscal/config.html",
        {
            "regime": cfg.regime(),
            "prestador": cfg.prestador(),
            "aliquota": cfg.aliquota_iss(),
            "codigo_servico": cfg.codigo_servico(),
            "email_ok": cfg.email_configurado(),
            "pix": cfg.pix(),
            "smtp": {
                "host": Setting_val("EMAIL_HOST"),
                "port": Setting_val("EMAIL_PORT"),
                "user": Setting_val("EMAIL_HOST_USER"),
                "password_set": bool(Setting_val("EMAIL_HOST_PASSWORD")),
                "from_email": Setting_val("EMAIL_FROM"),
                "tls": Setting_val("EMAIL_USE_TLS"),
            },
        },
    )


def Setting_val(chave):
    from core.models import Setting

    return Setting.get(chave, "")


@login_required
def fiscal_pacote_contador(request):
    """Gera .zip mensal com Livro Caixa CSV + Balancete CSV + Documentos Fiscais CSV.

    GET  → download direto do .zip
    POST → envia o .zip por e-mail para o contador via SMTP local
    """
    import csv
    import zipfile

    mes_str = request.GET.get("mes") or request.POST.get("mes")
    primeiro, proximo, _, _ = _periodo(mes_str)
    mes_label = primeiro.strftime("%Y-%m")

    def _fmt(val):
        return f"{Decimal(val or 0):.2f}".replace(".", ",")

    qs = (
        Transaction.objects.filter(data__gte=primeiro, data__lt=proximo, status="efetivado")
        .select_related("patient")
        .order_by("data", "criado_em")
    )

    # 1. Livro caixa CSV
    b_livro = io.StringIO()
    b_livro.write("\ufeff")
    wl = csv.writer(b_livro, delimiter=";")
    ent_ant = Transaction.objects.filter(data__lt=primeiro, status="efetivado", tipo="entrada").aggregate(t=Sum("valor"))["t"] or Decimal("0")
    sai_ant = Transaction.objects.filter(data__lt=primeiro, status="efetivado", tipo="saida").aggregate(t=Sum("valor"))["t"] or Decimal("0")
    saldo = ent_ant - sai_ant
    wl.writerow(["Data", "Tipo", "Categoria", "Conta contabil", "Historico", "Paciente", "Metodo", "Debito (R$)", "Credito (R$)", "Taxa (R$)", "Imposto (R$)", "Saldo (R$)"])
    contas = {}
    for t in qs:
        if t.tipo == "entrada":
            saldo += t.valor
            deb, cred = Decimal("0"), t.valor
        else:
            saldo -= t.valor
            deb, cred = t.valor, Decimal("0")
        c = contas.setdefault(t.conta or "sem_conta", {"ent": Decimal("0"), "sai": Decimal("0")})
        c["ent"] += cred
        c["sai"] += deb
        wl.writerow([t.data.strftime("%d/%m/%Y"), t.get_tipo_display(), t.get_categoria_display_custom(), t.get_conta_display_custom(), t.descricao or "", t.patient.nome if t.patient else "", t.get_metodo_display(), _fmt(deb), _fmt(cred), _fmt(t.taxa), _fmt(t.imposto), _fmt(saldo)])

    # 2. Balancete CSV
    b_bal = io.StringIO()
    b_bal.write("\ufeff")
    wb = csv.writer(b_bal, delimiter=";")
    wb.writerow(["Conta", "Label", "Entradas (R$)", "Saidas (R$)", "Saldo (R$)"])
    plano_dict = dict(Transaction.PLANO_CONTAS)
    for k, v in sorted(contas.items(), key=lambda it: -abs(it[1]["ent"] - it[1]["sai"])):
        wb.writerow([k, plano_dict.get(k, "Sem conta definida"), _fmt(v["ent"]), _fmt(v["sai"]), _fmt(v["ent"] - v["sai"])])

    # 3. Documentos fiscais CSV
    b_doc = io.StringIO()
    b_doc.write("\ufeff")
    wd = csv.writer(b_doc, delimiter=";")
    wd.writerow(["Tipo", "Numero", "Status", "Paciente", "CPF/CNPJ", "Valor (R$)", "ISS (R$)", "NFS-e Oficial", "Chave Acesso", "Emitido em"])
    docs = DocumentoFiscal.objects.filter(criado_em__date__gte=primeiro, criado_em__date__lt=proximo).select_related("patient").order_by("criado_em")
    for d in docs:
        wd.writerow([d.get_tipo_display(), d.numero, d.get_status_display(), d.patient.nome, d.patient.documento or "", _fmt(d.valor_servico), _fmt(d.valor_iss), d.numero_oficial, d.chave_acesso, d.emitido_em.strftime("%d/%m/%Y %H:%M") if d.emitido_em else ""])

    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(f"livro-caixa-{mes_label}.csv", b_livro.getvalue().encode("utf-8"))
        zf.writestr(f"balancete-{mes_label}.csv", b_bal.getvalue().encode("utf-8"))
        zf.writestr(f"documentos-fiscais-{mes_label}.csv", b_doc.getvalue().encode("utf-8"))
    zbytes = zbuf.getvalue()
    fname = f"acuos-contador-{mes_label}.zip"

    if request.method == "POST":
        destino = (request.POST.get("email") or "").strip()
        if not destino:
            messages.error(request, "Informe o e-mail do contador.")
            return redirect(f"{reverse('fiscal_contabil')}?mes={mes_label}")
        ok, det = cfg.enviar_email(
            destino,
            f"Fechamento contábil {mes_label} — {cfg.prestador()['nome']}",
            f"Segue anexo o pacote mensal ({mes_label}) com Livro Caixa, Balancete e Documentos Fiscais em CSV.",
            anexo_nome=fname,
            anexo_bytes=zbytes,
            content_type="application/zip",
        )
        if ok:
            messages.success(request, f"Pacote {fname} enviado para {destino}.")
        else:
            messages.error(request, f"Falha ao enviar para {destino}: {det}")
        return redirect(f"{reverse('fiscal_contabil')}?mes={mes_label}")

    resp = HttpResponse(zbytes, content_type="application/zip")
    resp["Content-Disposition"] = f'attachment; filename="{fname}"'
    return resp


@login_required
def nfse_simular_dps(request, pk):
    """Testa localmente o adaptador NFS-e Nacional (gera DPS sem transmitir)."""
    from django.http import JsonResponse

    from .nfse_api import transmitir_nfse

    doc = get_object_or_404(DocumentoFiscal, pk=pk)
    if doc.tipo != "nfse":
        return JsonResponse({"ok": False, "mensagem": "Apenas documentos do tipo NFS-e."}, status=400)
    return JsonResponse(transmitir_nfse(doc))
