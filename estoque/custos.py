"""Estimativa de custo por sessão: insumos + rateio de fixos + domicílio."""

from decimal import Decimal

from django.utils import timezone

from core.models import Setting

from .models import CustoFixo, Material


def sessoes_mes_estimadas():
    """Média de consultas concluídas nos últimos 90 dias; fallback configurável."""
    from agenda.models import Appointment

    hoje = timezone.localdate()
    ini = hoje - timezone.timedelta(days=90)
    n = Appointment.objects.filter(
        inicio__date__gte=ini, status="concluido"
    ).count()
    # menos de ~10 sessões/mês de histórico = amostra insuficiente p/ rateio
    media = Decimal(n) / Decimal("3")
    if media >= 10:
        return media.quantize(Decimal("0.1"))
    try:
        cfg = Decimal(str(Setting.get("CUSTO_SESSOES_MES", "40") or 40))
        return cfg if cfg > 0 else Decimal("40")
    except Exception:
        return Decimal("40")


def insumos_por_sessao():
    """Soma do custo de materiais por sessão + detalhamento."""
    mats = Material.objects.filter(ativo=True)
    itens = [
        {"nome": m.nome, "valor": m.custo_sessao}
        for m in mats
        if m.custo_sessao is not None
    ]
    return sum((i["valor"] for i in itens), Decimal("0")), itens


def fixos_mensais():
    return sum(
        (c.valor_mensal for c in CustoFixo.objects.filter(ativo=True, tipo="mensal")),
        Decimal("0"),
    )


def custo_domicilio():
    """Total cobrado/custado por atendimento a domicílio."""
    return sum(
        (
            c.valor
            for c in CustoFixo.objects.filter(ativo=True, tipo="domicilio")
        ),
        Decimal("0"),
    )


def imposto_pct():
    try:
        return Decimal(str(Setting.get("FINANCEIRO_IMPOSTO_PCT", "0") or 0))
    except Exception:
        return Decimal("0")


def breakdown_custo_sessao(local="consultorio"):
    """Breakdown completo do custo estimado de uma sessão."""
    insumos, itens = insumos_por_sessao()
    sessoes_mes = sessoes_mes_estimadas()
    fixos_mes = fixos_mensais()
    fixo_sessao = (fixos_mes / sessoes_mes) if sessoes_mes else Decimal("0")
    dom = custo_domicilio() if local == "domicilio" else Decimal("0")
    total = insumos + fixo_sessao + dom
    return {
        "insumos": insumos,
        "insumos_itens": itens,
        "fixos_mes": fixos_mes,
        "sessoes_mes": sessoes_mes,
        "fixo_sessao": fixo_sessao.quantize(Decimal("0.01")),
        "deslocamento": dom,
        "imposto_pct": imposto_pct(),
        "total": total.quantize(Decimal("0.01")),
    }
