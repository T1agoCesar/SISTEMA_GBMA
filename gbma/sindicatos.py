"""
Sugestão de sindicato pelo CNAE principal do cartão CNPJ.

Regras confirmadas pelo usuário:
- Vale SOMENTE o CNAE principal; os secundários nunca são usados.
- O resultado é sempre uma SUGESTÃO para um humano conferir.
- CNAE em mais de uma lista, ou em nenhuma: revisão manual.
"""

import re
import sys
from pathlib import Path

from .textos import tirar_acentos


def _pasta_cnaes():
    """
    Pasta das listas de CNAE. No executável (.exe), usa primeiro a pasta
    config/cnaes ao lado do programa (para a equipe poder editar as listas)
    e, se não existir, a cópia embutida.
    """
    if getattr(sys, "frozen", False):
        ao_lado = Path(sys.executable).resolve().parent / "config" / "cnaes"
        if ao_lado.exists():
            return ao_lado
        return Path(getattr(sys, "_MEIPASS", ao_lado.parent.parent)) / "config" / "cnaes"
    return Path(__file__).resolve().parent.parent / "config" / "cnaes"


PASTA_CNAES_PADRAO = _pasta_cnaes()

# Um CNAE na lista do sindicato: "* **5611-2/01**"
PADRAO_CNAE_LISTA = re.compile(r"^\s*\*\s+\*\*(\d{4})-(\d)/(\d{2})\*\*")
# Um CNAE no cartão CNPJ: 56.11-2-01 (com variações)
PADRAO_CNAE_CARTAO = re.compile(
    r"(\d{2})\s*\.?\s*(\d{2})\s*-?\s*(\d)\s*[-/]?\s*(\d{2})"
)
PADRAO_NOME_SINDICATO = re.compile(r"\b([A-Z]{4,}-PE)\b")


def formatar_cnae(sete_digitos):
    """'5611201' -> '5611-2/01'."""
    d = sete_digitos
    return f"{d[0:4]}-{d[4]}/{d[5:7]}"


def carregar_listas_sindicatos(pasta=PASTA_CNAES_PADRAO):
    """Nome do sindicato -> conjunto de CNAEs de 7 dígitos."""
    listas = {}
    pasta = Path(pasta)
    if not pasta.exists():
        return listas

    for arquivo in sorted(pasta.glob("*.md")):
        linhas = arquivo.read_text(encoding="utf-8", errors="ignore").splitlines()
        nome = arquivo.stem.upper()
        if linhas:
            achado = PADRAO_NOME_SINDICATO.search(linhas[0])
            if achado:
                nome = achado.group(1)

        cnaes = set()
        for linha in linhas:
            achado = PADRAO_CNAE_LISTA.match(linha)
            if achado:
                cnaes.add("".join(achado.groups()))
        if cnaes:
            listas[nome] = cnaes

    return listas


def ler_cnae_principal(texto):
    """CNAE principal (7 dígitos) do texto do cartão CNPJ, ou None."""
    texto = tirar_acentos(texto or "").upper()
    titulo = "ATIVIDADE ECONOMICA PRINCIPAL"
    posicao = texto.find(titulo)
    if posicao == -1:
        return None

    trecho = texto[posicao + len(titulo):]
    fim = trecho.find("SECUNDARIA")
    if fim != -1:
        trecho = trecho[:fim]

    achado = PADRAO_CNAE_CARTAO.search(trecho)
    return "".join(achado.groups()) if achado else None


def sugerir_sindicato(cnae, listas):
    """Devolve (sindicato ou None, mensagem)."""
    if not listas:
        return None, "Nenhuma lista de CNAE em config/cnaes: revisão manual"
    if cnae is None:
        return None, "CNAE principal não encontrado: revisão manual"

    encontrados = [nome for nome, cnaes in listas.items() if cnae in cnaes]
    if len(encontrados) == 1:
        return encontrados[0], f"Sugestão pelo CNAE {formatar_cnae(cnae)}: confira"
    if len(encontrados) > 1:
        return None, (
            f"CNAE {formatar_cnae(cnae)} está em mais de uma lista ("
            + ", ".join(encontrados) + "): revisão manual"
        )
    return None, f"CNAE {formatar_cnae(cnae)} não está em nenhuma lista: revisão manual"
