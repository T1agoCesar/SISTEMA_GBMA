"""Dados da empresa: CNPJ, nome empresarial, tipo e vigência."""

import re
from datetime import date

from .textos import tirar_acentos

PADRAO_CNPJ = re.compile(
    r"(?<!\d)(\d{2})\s*\.?\s*(\d{3})\s*\.?\s*(\d{3})\s*/?\s*(\d{4})\s*-?\s*(\d{2})(?!\d)"
)

MEI = "MEI"
NORMAL = "NORMAL"
CONFLITO = "CONFLITO"
NAO_IDENTIFICADO = "NAO_IDENTIFICADO"

NOMES_TIPO_EMPRESA = {
    MEI: "MEI (CCMEI)",
    NORMAL: "NORMAL (Contrato Social)",
    CONFLITO: "CONFLITO (CCMEI e Contrato Social)",
    NAO_IDENTIFICADO: "Não identificado",
}

# Rótulos que encerram o nome empresarial no cartão CNPJ / CCMEI.
FIM_NOME_EMPRESARIAL = [
    "TITULO DO ESTABELECIMENTO",
    "NOME DE FANTASIA",
    "NOME FANTASIA",
    "PORTE",
    "CODIGO E DESCRICAO",
    "CAPITAL SOCIAL",
    "NUMERO DE INSCRICAO",
    "CNPJ",
]


def cnpj_valido(digitos):
    """Confere os dígitos verificadores de um CNPJ de 14 dígitos."""
    if len(digitos) != 14 or not digitos.isdigit() or len(set(digitos)) == 1:
        return False

    def digito(base, pesos):
        soma = sum(int(n) * p for n, p in zip(base, pesos))
        resto = soma % 11
        return "0" if resto < 2 else str(11 - resto)

    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6] + pesos1
    d1 = digito(digitos[:12], pesos1)
    d2 = digito(digitos[:12] + d1, pesos2)
    return digitos[-2:] == d1 + d2


def formatar_cnpj(digitos):
    d = re.sub(r"\D", "", digitos or "")
    if len(d) != 14:
        return digitos or ""
    return f"{d[:2]}.{d[2:5]}.{d[5:8]}/{d[8:12]}-{d[12:]}"


def encontrar_cnpj(texto):
    """Primeiro CNPJ com dígitos verificadores válidos (14 dígitos) ou None."""
    for achado in PADRAO_CNPJ.finditer(texto or ""):
        digitos = "".join(achado.groups())
        if cnpj_valido(digitos):
            return digitos
    return None


def encontrar_nome_empresarial(texto):
    """Nome que vem após o rótulo 'NOME EMPRESARIAL' (cartão CNPJ / CCMEI)."""
    if not texto:
        return None
    linhas = [linha.strip() for linha in texto.splitlines()]
    for i, linha in enumerate(linhas):
        normal = tirar_acentos(linha).upper()
        posicao = normal.find("NOME EMPRESARIAL")
        if posicao == -1:
            continue
        resto = linha[posicao + len("NOME EMPRESARIAL"):].strip(" :-")
        candidatos = [resto] + linhas[i + 1:i + 4]
        for candidato in candidatos:
            candidato = candidato.strip(" :-")
            if not candidato:
                continue
            normal_c = tirar_acentos(candidato).upper()
            if any(normal_c.startswith(fim) for fim in FIM_NOME_EMPRESARIAL):
                break
            for fim in FIM_NOME_EMPRESARIAL:
                corte = normal_c.find(fim)
                if corte > 0:
                    candidato = candidato[:corte]
            candidato = " ".join(candidato.split()).strip(" :-")
            if len(candidato) >= 3 and any(c.isalpha() for c in candidato):
                return candidato.upper()
    return None


def identificar_tipo_empresa(tem_ccmei, tem_contrato):
    if tem_ccmei and tem_contrato:
        return CONFLITO
    if tem_ccmei:
        return MEI
    if tem_contrato:
        return NORMAL
    return NAO_IDENTIFICADO


def calcular_vigencia(data_entrada):
    """
    Regra da GBMA: se a empresa entrou no sistema ATÉ o dia 15, a
    vigência é no mesmo mês; depois do dia 15, no mês seguinte.
    Devolve o primeiro dia do mês de vigência.
    """
    if data_entrada.day <= 15:
        return date(data_entrada.year, data_entrada.month, 1)
    if data_entrada.month == 12:
        return date(data_entrada.year + 1, 1, 1)
    return date(data_entrada.year, data_entrada.month + 1, 1)


def formatar_vigencia(vigencia):
    return vigencia.strftime("%d/%m/%Y")
