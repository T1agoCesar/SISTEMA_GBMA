"""
Identificação do tipo de cada documento.

Primeiro procura expressões específicas no CONTEÚDO (mais confiável);
se não achar, usa o NOME do arquivo. A ordem das listas importa:
documentos que citam outros (ex.: o contrato social cita a carteira
de identidade dos sócios) vêm antes.
"""

from .textos import contem_expressao, preparar_texto

CNPJ = "CNPJ"
CCMEI = "CCMEI"
CONTRATO_SOCIAL = "CONTRATO_SOCIAL"
RG = "RG"
CNH = "CNH"
CPF = "CPF"
CERTIDAO_NASCIMENTO = "CERTIDAO_NASCIMENTO"
CERTIDAO_CASAMENTO = "CERTIDAO_CASAMENTO"
UNIAO_ESTAVEL = "UNIAO_ESTAVEL"
CTPS = "CTPS"
FGTS = "FGTS"
ESOCIAL = "ESOCIAL"
DESCONHECIDO = "DESCONHECIDO"

NOMES_TIPOS = {
    CNPJ: "Cartão CNPJ",
    CCMEI: "CCMEI",
    CONTRATO_SOCIAL: "Contrato Social",
    RG: "RG",
    CNH: "CNH",
    CPF: "CPF",
    CERTIDAO_NASCIMENTO: "Certidão de nascimento",
    CERTIDAO_CASAMENTO: "Certidão de casamento",
    UNIAO_ESTAVEL: "União estável",
    CTPS: "Carteira de trabalho",
    FGTS: "FGTS",
    ESOCIAL: "eSocial",
    DESCONHECIDO: "Não identificado",
}

# Nome usado ao copiar o arquivo para a pasta final.
NOMES_ARQUIVO = {
    CNPJ: "CARTAO CNPJ",
    CCMEI: "CCMEI",
    CONTRATO_SOCIAL: "CONTRATO SOCIAL",
    RG: "RG",
    CNH: "CNH",
    CPF: "CPF",
    CERTIDAO_NASCIMENTO: "CERTIDAO DE NASCIMENTO",
    CERTIDAO_CASAMENTO: "CERTIDAO DE CASAMENTO",
    UNIAO_ESTAVEL: "UNIAO ESTAVEL",
    CTPS: "CARTEIRA DE TRABALHO",
    FGTS: "FGTS",
    ESOCIAL: "ESOCIAL",
    DESCONHECIDO: "NAO IDENTIFICADO",
}

# Documentos da empresa (vão para a subpasta EMPRESA).
TIPOS_EMPRESA = {CNPJ, CCMEI, CONTRATO_SOCIAL, FGTS, ESOCIAL}

# Documentos que identificam uma pessoa (cada um gera ou completa
# um beneficiário).
TIPOS_PESSOAIS = {RG, CNH, CPF, CTPS, CERTIDAO_NASCIMENTO}

# Documentos que comprovam o vínculo de cônjuge.
TIPOS_VINCULO_CONJUGE = {CERTIDAO_CASAMENTO, UNIAO_ESTAVEL}

TIPOS_IDENTIDADE = {RG, CNH}

CONTEUDO = [
    (CCMEI, [
        "certificado da condicao de microempreendedor individual",
        "ccmei",
    ]),
    (CONTRATO_SOCIAL, [
        "contrato social",
        "alteracao contratual",
        "instrumento particular de constituicao",
        "requerimento de empresario",
    ]),
    (CNPJ, [
        "comprovante de inscricao e de situacao cadastral",
    ]),
    (UNIAO_ESTAVEL, ["uniao estavel"]),
    (CERTIDAO_CASAMENTO, [
        "certidao de casamento",
        "registro de casamento",
    ]),
    (CERTIDAO_NASCIMENTO, [
        "certidao de nascimento",
        "registro de nascimento",
    ]),
    (CTPS, ["carteira de trabalho"]),
    (FGTS, [
        "certificado de regularidade do fgts",
        "fundo de garantia do tempo de servico",
        "fgts digital",
        "guia do fgts",
    ]),
    (ESOCIAL, ["esocial"]),
    (CNH, [
        "carteira nacional de habilitacao",
        "permissao para dirigir",
        "departamento nacional de transito",
    ]),
    (RG, [
        "carteira de identidade",
        "registro geral",
        "instituto de identificacao",
    ]),
    (CPF, ["cadastro de pessoas fisicas"]),
    (CNPJ, ["cadastro nacional da pessoa juridica"]),
    (FGTS, ["fgts"]),
]

NOME_ARQUIVO = [
    (CCMEI, ["ccmei", "mei", "microempreendedor"]),
    (CONTRATO_SOCIAL, [
        "contrato social", "contrato", "alteracao contratual",
        "requerimento de empresario",
    ]),
    (CNPJ, ["cnpj", "cartao cnpj"]),
    (UNIAO_ESTAVEL, ["uniao estavel", "uniao"]),
    (CERTIDAO_CASAMENTO, ["casamento"]),
    (CERTIDAO_NASCIMENTO, ["nascimento"]),
    (CTPS, ["ctps", "carteira de trabalho"]),
    (FGTS, ["fgts"]),
    (ESOCIAL, ["esocial"]),
    (CNH, ["cnh", "habilitacao"]),
    (RG, ["rg", "identidade", "cin"]),
    (CPF, ["cpf"]),
]


def _procurar(texto_preparado, regras):
    for tipo, expressoes in regras:
        for expressao in expressoes:
            if contem_expressao(texto_preparado, expressao):
                return tipo
    return None


def classificar_documento(nome_arquivo, texto):
    """
    Devolve (tipo, origem). O tipo é uma das constantes deste módulo.
    """
    if texto and texto.strip():
        tipo = _procurar(preparar_texto(texto), CONTEUDO)
        if tipo:
            return tipo, "Conteúdo"

    from pathlib import Path
    tipo = _procurar(preparar_texto(Path(nome_arquivo).stem), NOME_ARQUIVO)
    if tipo:
        return tipo, "Nome do arquivo"

    return DESCONHECIDO, "Não identificado"
