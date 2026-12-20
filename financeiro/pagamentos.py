"""Taxas dos gateways de pagamento (Mercado Pago, Stripe, PagSeguro).

As tarifas mudam com frequência — os percentuais/fixos ficam configuráveis
em Ajustes → 💳 Pagamentos, no formato "pct;fixo" (ex.: "3.99;0.39").
Valores abaixo são os padrões de referência (nov/2025) e podem ser
atualizados a qualquer momento sem mexer em código.
"""

from decimal import Decimal, InvalidOperation

from core.models import Setting

GATEWAYS = [
    {
        "key": "mercadopago",
        "prefixo": "PAGAMENTO_MP",
        "nome": "Mercado Pago",
        "site": "https://www.mercadopago.com.br/developers",
        "resumo": "Aprovacao imediata, sem mensalidade. Credito D0 4,98% / D30 ~3,99%; debito 1,99%; Pix 0,99%.",
    },
    {
        "key": "stripe",
        "prefixo": "PAGAMENTO_STRIPE",
        "nome": "Stripe",
        "site": "https://stripe.com/br",
        "resumo": "Melhor API e documentacao do mercado; cobranca internacional. Credito 3,99% + R$ 0,39; Pix 1,19%.",
    },
    {
        "key": "pagseguro",
        "prefixo": "PAGAMENTO_PAGSEGURO",
        "nome": "PagSeguro",
        "site": "https://dev.pagseguro.uol.com.br",
        "resumo": "Popular no BR, checkout transparente, sem mensalidade. Credito ~4,99%; confira a tabela vigente.",
    },
]

# padrões "pct;fixo" por metodo
DEFAULTS = {
    "mercadopago": {"credito": "4.98;0", "debito": "1.99;0", "pix": "0.99"},
    "stripe": {"credito": "3.99;0.39", "debito": "3.99;0.39", "pix": "1.19"},
    "pagseguro": {"credito": "4.99;0", "debito": "3.99;0", "pix": "1.99"},
}


def _parse_taxa(bruto: str, padrao: str) -> tuple[Decimal, Decimal]:
    """'3.99;0.39' → (Decimal('3.99'), Decimal('0.39'))."""
    partes = (bruto or padrao).split(";")
    try:
        pct = Decimal(str(partes[0]).strip().replace(",", "."))
    except (InvalidOperation, IndexError):
        pct = Decimal("0")
    try:
        fixo = Decimal(str(partes[1]).strip().replace(",", ".")) if len(partes) > 1 else Decimal("0")
    except (InvalidOperation, IndexError):
        fixo = Decimal("0")
    return pct, fixo


def taxas_gateway(gw: dict) -> dict:
    """Retorna {'credito': (pct,fixo), 'debito': (pct,fixo), 'pix': pct} configuradas."""
    out = {}
    for metodo in ("credito", "debito"):
        bruto = Setting.get(f"{gw['prefixo']}_{metodo.upper()}", "")
        padrao = DEFAULTS[gw["key"]][metodo]
        out[metodo] = _parse_taxa(bruto, padrao)
    pix_bruto = Setting.get(f"{gw['prefixo']}_PIX", "")
    try:
        out["pix"] = Decimal(str(pix_bruto or DEFAULTS[gw["key"]]["pix"]).replace(",", "."))
    except InvalidOperation:
        out["pix"] = Decimal(str(DEFAULTS[gw["key"]]["pix"]))
    return out


def liquido(valor, pct: Decimal, fixo: Decimal = Decimal("0")) -> Decimal:
    """Quanto cai na conta ao receber `valor` com taxa pct% + fixo R$."""
    taxa = (valor * pct / Decimal("100") + fixo).quantize(Decimal("0.01"))
    return valor - taxa


def simulacao(valor: Decimal) -> list:
    """Para um valor bruto, calcula líquido por gateway e método."""
    rows = []
    for gw in GATEWAYS:
        t = taxas_gateway(gw)
        for metodo, label in (("credito", "Crédito"), ("debito", "Débito"), ("pix", "Pix")):
            if metodo == "pix":
                pct, fixo = t["pix"], Decimal("0")
            else:
                pct, fixo = t[metodo]
            taxa = (valor * pct / Decimal("100") + fixo).quantize(Decimal("0.01"))
            rows.append({
                "gateway": gw["nome"],
                "metodo": label,
                "pct": pct,
                "fixo": fixo,
                "taxa": taxa,
                "liquido": valor - taxa,
            })
    return rows
