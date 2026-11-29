"""Cifras en español: punto de miles, coma decimal y «USD» adelante."""

from __future__ import annotations


def miles(valor: float) -> str:
    """1234567.8 -> "1.234.568"."""
    return f"{round(valor):,}".replace(",", ".")


def usd(valor: float) -> str:
    """1234567.8 -> "USD 1.234.568"; −5 -> "−USD 5"."""
    signo = "−" if round(valor) < 0 else ""
    return f"{signo}USD {miles(abs(valor))}"


def usd_miles(valor: float) -> str:
    """820667 -> "USD 821 mil"."""
    signo = "−" if round(valor / 1e3) < 0 else ""
    return f"{signo}USD {miles(abs(valor) / 1e3)} mil"


def usd_redondo(valor: float, paso: float = 10_000.0) -> str:
    """820667 -> "USD 820 mil": redondeado a ``paso`` (las cifras de titular, sin falsa precisión)."""
    return usd_miles(round(valor / paso) * paso)


def millones(valor: float, decimales: int = 2) -> str:
    """6143500 -> "USD 6,14 millones"."""
    return f"USD {valor / 1e6:.{decimales}f} millones".replace(".", ",")


def decimal(valor: float, decimales: int = 1) -> str:
    """2.345 -> "2,3"; con signo menos tipográfico."""
    texto = f"{abs(valor):.{decimales}f}".replace(".", ",")
    return f"−{texto}" if valor < 0 and float(f"{abs(valor):.{decimales}f}") != 0 else texto


def pct(fraccion: float | None, decimales: int = 1, signo: bool = False) -> str:
    """0.0751 -> "7,5 %"; con ``signo``, "+7,5 %" o "−7,5 %"; ``None`` -> "sin TIR"."""
    if fraccion is None:
        return "sin TIR"
    texto = f"{abs(fraccion) * 100:.{decimales}f}".replace(".", ",")
    cero = float(texto.replace(",", ".")) == 0
    if signo:
        return f"{'+' if fraccion >= 0 or cero else '−'}{texto} %"
    return f"{'−' if fraccion < 0 and not cero else ''}{texto} %"


def pp(fraccion: float, decimales: int = 1) -> str:
    """0.03 -> "+3,0 pp"."""
    texto = f"{abs(fraccion) * 100:.{decimales}f}".replace(".", ",")
    return f"{'+' if fraccion >= 0 else '−'}{texto} pp"


def meses(n: float) -> str:
    """1 -> "1 mes"; 3 -> "3 meses"."""
    entero = round(n)
    return f"{entero} mes" if entero == 1 else f"{entero} meses"
