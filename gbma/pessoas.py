"""
Beneficiários (vidas): leitura dos dados pessoais e regras de
titular / dependente definidas pela GBMA.

Regras:
- TITULAR DONO: o nome aparece no CCMEI ou no Contrato Social.
  O dono nunca pode ser dependente.
- TITULAR FUNCIONÁRIO: o nome NÃO aparece no CCMEI / Contrato Social,
  mas aparece na carteira de trabalho E no FGTS.
- DEPENDENTE FILHO: o RG, a CNH ou a certidão de nascimento dele
  contém o nome do titular (dono ou funcionário) e ele tem no máximo
  23 anos e 11 meses na data em que os documentos entraram no sistema.
- DEPENDENTE CÔNJUGE: uma certidão de casamento ou de união estável
  contém o nome dele E o nome do titular. Sem limite de idade.
- Quem não se encaixa fica "A DEFINIR" para revisão manual.
"""

import re
from dataclasses import dataclass, field
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path
from typing import Optional

from . import documentos as doc
from .textos import preparar_texto, tirar_acentos

TITULAR_DONO = "TITULAR_DONO"
TITULAR_FUNCIONARIO = "TITULAR_FUNCIONARIO"
DEPENDENTE_FILHO = "DEPENDENTE_FILHO"
DEPENDENTE_CONJUGE = "DEPENDENTE_CONJUGE"
A_DEFINIR = "A_DEFINIR"

NOMES_PAPEIS = {
    TITULAR_DONO: "Titular (dono)",
    TITULAR_FUNCIONARIO: "Titular (funcionário)",
    DEPENDENTE_FILHO: "Dependente (filho)",
    DEPENDENTE_CONJUGE: "Dependente (cônjuge)",
    A_DEFINIR: "A definir",
}

PASTA_PAPEIS = {
    TITULAR_DONO: "TITULAR DONO",
    TITULAR_FUNCIONARIO: "TITULAR FUNCIONARIO",
    DEPENDENTE_FILHO: "DEPENDENTE FILHO",
    DEPENDENTE_CONJUGE: "DEPENDENTE CONJUGE",
    A_DEFINIR: "A DEFINIR",
}

TITULARES = (TITULAR_DONO, TITULAR_FUNCIONARIO)
DEPENDENTES = (DEPENDENTE_FILHO, DEPENDENTE_CONJUGE)
PAPEIS_VALIDOS = TITULARES + DEPENDENTES

# Idade máxima do dependente filho: 23 anos e 11 meses.
IDADE_MAXIMA_FILHO_MESES = 23 * 12 + 11


@dataclass
class Pessoa:
    id: int
    nome: str
    nascimento: Optional[date] = None
    papel: str = A_DEFINIR
    titular_id: Optional[int] = None
    motivo: str = ""

    @property
    def conta_como_vida(self):
        return self.papel in PAPEIS_VALIDOS


# ---------------------------------------------------------------
# Leitura de nome e data de nascimento
# ---------------------------------------------------------------

ROTULOS_NOME = (
    "NOME COMPLETO", "NOME CIVIL", "NOME DO REGISTRADO",
    "NOME DO TITULAR", "NOME E SOBRENOME", "NOME",
)
ROTULOS_NOME_IGNORAR = (
    "NOME SOCIAL", "NOME DO PAI", "NOME DA MAE", "NOME EMPRESARIAL",
    "NOME DE FANTASIA", "NOME FANTASIA", "NOME DOS PAIS",
)
# Palavras que indicam que a linha não é um nome de pessoa.
PALAVRAS_NAO_NOME = {
    "FILIACAO", "DATA", "NASCIMENTO", "REPUBLICA", "FEDERATIVA",
    "BRASIL", "CPF", "REGISTRO", "GERAL", "CARTEIRA", "IDENTIDADE",
    "VALIDA", "TERRITORIO", "NACIONAL", "ASSINATURA", "NATURALIDADE",
    "DOC", "ORGAO", "EMISSOR", "CATEGORIA", "HABILITACAO", "SEXO",
    "LOCAL", "CERTIDAO", "CARTORIO", "MATRICULA", "SOCIAL", "PAI", "MAE",
    "EXPEDICAO", "VALIDADE", "TRABALHO", "PREVIDENCIA", "MINISTERIO",
    "SECRETARIA", "SEGURANCA", "INSTITUTO", "ESTADO", "GOVERNO",
}
# Palavras do nome do arquivo que não fazem parte do nome da pessoa.
PALAVRAS_ARQUIVO = {
    "RG", "CNH", "CPF", "CIN", "CTPS", "DOC", "DOCUMENTO", "DOCUMENTOS",
    "IDENTIDADE", "CERTIDAO", "NASCIMENTO", "CASAMENTO", "CARTEIRA",
    "TRABALHO", "HABILITACAO", "FRENTE", "VERSO", "COPIA", "SCAN",
    "DIGITALIZADO", "TITULAR", "DEPENDENTE", "FILHO", "FILHA", "CONJUGE",
    "ESPOSA", "ESPOSO", "MARIDO", "SOCIO", "SOCIA", "FUNCIONARIO",
    "FUNCIONARIA", "PDF", "IMG", "IMAGEM", "FOTO", "WHATSAPP", "IMAGE",
}
PARTICULAS = {"DE", "DA", "DO", "DAS", "DOS", "E"}

PADRAO_DATA = re.compile(r"(\d{2})\s*[/.\-]\s*(\d{2})\s*[/.\-]\s*(\d{4})")


def _parece_nome(texto):
    """Verifica se um trecho parece o nome completo de uma pessoa."""
    limpo = tirar_acentos(texto).upper()
    limpo = re.sub(r"[^A-Z ]", " ", limpo)
    palavras = limpo.split()
    if not 2 <= len(palavras) <= 9:
        return False
    if any(p in PALAVRAS_NAO_NOME for p in palavras):
        return False
    significativas = [p for p in palavras if p not in PARTICULAS]
    return len(significativas) >= 2 and all(len(p) >= 2 for p in significativas)


def _limpar_nome(texto):
    texto = re.sub(r"[^A-Za-zÀ-ÿ ]", " ", texto)
    return " ".join(texto.split()).upper()


def ler_nome(texto):
    """Nome da pessoa que vem após o rótulo NOME no documento, ou None."""
    if not texto:
        return None
    linhas = [linha.strip() for linha in texto.splitlines()]
    for i, linha in enumerate(linhas):
        normal = tirar_acentos(linha).upper().strip()
        if any(normal.startswith(r) for r in ROTULOS_NOME_IGNORAR):
            continue
        for rotulo in ROTULOS_NOME:
            if not normal.startswith(rotulo):
                continue
            resto = linha[len(rotulo):].strip(" :-/")
            # "NOMEMARIA" (sem espaço) não é rótulo
            if resto and not linha[len(rotulo)] in " :-/\t":
                break
            candidatos = [resto] + [l for l in linhas[i + 1:i + 3] if l]
            for candidato in candidatos:
                if candidato and _parece_nome(candidato):
                    return _limpar_nome(candidato)
            break
    return None


def nome_pelo_arquivo(nome_arquivo):
    """Tenta tirar o nome da pessoa do nome do arquivo ('RG MARIA SILVA.pdf')."""
    stem = tirar_acentos(Path(nome_arquivo).stem).upper()
    palavras = re.sub(r"[^A-Z]", " ", stem).split()
    palavras = [p for p in palavras if p not in PALAVRAS_ARQUIVO]
    # Partículas soltas no começo ou no fim não fazem parte do nome
    while palavras and palavras[0] in PARTICULAS:
        palavras.pop(0)
    while palavras and palavras[-1] in PARTICULAS:
        palavras.pop()
    if len([p for p in palavras if p not in PARTICULAS]) >= 2 and all(len(p) >= 2 for p in palavras):
        return " ".join(palavras)
    return None


def ler_nascimento(texto):
    """Data após o rótulo de nascimento ('DATA DE NASCIMENTO', 'NASC.')."""
    if not texto:
        return None
    normal = tirar_acentos(texto).upper()
    for achado in re.finditer(r"NASC", normal):
        trecho = normal[achado.end():achado.end() + 90]
        data = PADRAO_DATA.search(trecho)
        if data:
            dia, mes, ano = (int(x) for x in data.groups())
            try:
                nascimento = date(ano, mes, dia)
            except ValueError:
                continue
            if 1900 <= ano <= date.today().year:
                return nascimento
    return None


# ---------------------------------------------------------------
# Comparação de nomes
# ---------------------------------------------------------------

def nomes_iguais(nome_a, nome_b):
    a = preparar_texto(nome_a).strip()
    b = preparar_texto(nome_b).strip()
    if not a or not b:
        return False
    if a == b:
        return True
    return SequenceMatcher(None, a, b).ratio() >= 0.92


def nome_no_texto(nome, texto):
    """
    O nome completo aparece no texto? Aceita pequenas diferenças de
    leitura (OCR), comparando trechos com o mesmo número de palavras.
    """
    alvo = preparar_texto(nome).strip()
    base = preparar_texto(texto)
    if not alvo:
        return False
    if f" {alvo} " in base:
        return True

    palavras_alvo = alvo.split()
    palavras = base.split()
    n = len(palavras_alvo)
    if n < 2 or len(palavras) < n:
        return False

    for i in range(len(palavras) - n + 1):
        # filtro rápido: primeira letra do primeiro e do último nome
        if palavras[i][0] != palavras_alvo[0][0]:
            continue
        trecho = " ".join(palavras[i:i + n])
        comparador = SequenceMatcher(None, alvo, trecho)
        if comparador.quick_ratio() >= 0.9 and comparador.ratio() >= 0.9:
            return True
    return False


def idade_em_meses(nascimento, referencia):
    meses = (referencia.year - nascimento.year) * 12 + (referencia.month - nascimento.month)
    if referencia.day < nascimento.day:
        meses -= 1
    return meses


def formatar_idade(nascimento, referencia):
    meses = idade_em_meses(nascimento, referencia)
    return f"{meses // 12} anos e {meses % 12} meses"


# ---------------------------------------------------------------
# Aplicação das regras
# ---------------------------------------------------------------

def textos_da_pessoa(pessoa, documentos, tipos=None):
    return [
        d.texto for d in documentos
        if d.pessoa_id == pessoa.id and (tipos is None or d.tipo in tipos)
    ]


def aplicar_regras(pessoas, documentos, data_entrada):
    """
    Define o papel de cada pessoa a partir dos documentos.
    Também liga cada certidão de casamento / união estável ao cônjuge.
    """
    texto_societario = "\n".join(
        d.texto for d in documentos if d.tipo in (doc.CCMEI, doc.CONTRATO_SOCIAL)
    )
    texto_fgts = "\n".join(d.texto for d in documentos if d.tipo == doc.FGTS)
    vinculos = [d for d in documentos if d.tipo in doc.TIPOS_VINCULO_CONJUGE]

    for pessoa in pessoas:
        pessoa.papel, pessoa.titular_id, pessoa.motivo = A_DEFINIR, None, ""

    # 1. Titular dono: nome no CCMEI ou Contrato Social.
    for pessoa in pessoas:
        if texto_societario and nome_no_texto(pessoa.nome, texto_societario):
            pessoa.papel = TITULAR_DONO
            pessoa.motivo = "Nome consta no CCMEI / Contrato Social"

    # 2. Titular funcionário: carteira de trabalho + FGTS com o nome.
    for pessoa in pessoas:
        if pessoa.papel != A_DEFINIR:
            continue
        ctps = textos_da_pessoa(pessoa, documentos, {doc.CTPS})
        tem_ctps = bool(ctps)
        tem_fgts = bool(texto_fgts) and nome_no_texto(pessoa.nome, texto_fgts)
        if tem_ctps and tem_fgts:
            pessoa.papel = TITULAR_FUNCIONARIO
            pessoa.motivo = "Nome na carteira de trabalho e no FGTS"
        elif tem_ctps:
            pessoa.motivo = "Tem carteira de trabalho, mas o nome não foi achado no FGTS"

    titulares = [p for p in pessoas if p.papel in TITULARES]

    # 3. Dependentes.
    for pessoa in pessoas:
        if pessoa.papel != A_DEFINIR:
            continue

        # 3a. Cônjuge: certidão de casamento / união estável com os dois nomes.
        conjuge_de = None
        for vinculo in vinculos:
            if not nome_no_texto(pessoa.nome, vinculo.texto):
                continue
            for titular in titulares:
                if nome_no_texto(titular.nome, vinculo.texto):
                    conjuge_de = titular
                    if vinculo.pessoa_id is None:
                        vinculo.pessoa_id = pessoa.id
                    break
            if conjuge_de:
                break

        if conjuge_de:
            pessoa.papel = DEPENDENTE_CONJUGE
            pessoa.titular_id = conjuge_de.id
            pessoa.motivo = f"Certidão de casamento / união estável com {conjuge_de.nome}"
            continue

        # 3b. Filho: RG, CNH ou certidão de nascimento com o nome do titular.
        textos_filiacao = textos_da_pessoa(
            pessoa, documentos, {doc.RG, doc.CNH, doc.CERTIDAO_NASCIMENTO}
        )
        filho_de = None
        for titular in titulares:
            if any(nome_no_texto(titular.nome, t) for t in textos_filiacao):
                filho_de = titular
                break

        if filho_de is None:
            if not pessoa.motivo:
                pessoa.motivo = (
                    "Não é dono nem funcionário e nenhum documento a liga "
                    "a um titular"
                )
            continue

        if pessoa.nascimento is None:
            pessoa.motivo = (
                f"Filho(a) de {filho_de.nome}, mas a data de nascimento "
                "não foi lida: informe para validar a idade"
            )
            pessoa.titular_id = filho_de.id
            continue

        idade = idade_em_meses(pessoa.nascimento, data_entrada)
        if idade > IDADE_MAXIMA_FILHO_MESES:
            pessoa.motivo = (
                f"Filho(a) de {filho_de.nome} com "
                f"{formatar_idade(pessoa.nascimento, data_entrada)}: "
                "acima de 23 anos e 11 meses"
            )
            pessoa.titular_id = filho_de.id
            continue

        pessoa.papel = DEPENDENTE_FILHO
        pessoa.titular_id = filho_de.id
        pessoa.motivo = (
            f"Filho(a) de {filho_de.nome}, "
            f"{formatar_idade(pessoa.nascimento, data_entrada)}"
        )


def validar_escolha_manual(pessoa, pessoas, data_entrada):
    """
    Confere uma escolha feita pelo usuário na tela.
    Devolve uma lista de avisos (vazia se estiver tudo certo).
    """
    avisos = []
    if pessoa.papel in DEPENDENTES:
        titular = next((p for p in pessoas if p.id == pessoa.titular_id), None)
        if titular is None or titular.papel not in TITULARES:
            avisos.append(f"{pessoa.nome}: dependente sem titular escolhido")
    if pessoa.papel == DEPENDENTE_FILHO:
        if pessoa.nascimento is None:
            avisos.append(f"{pessoa.nome}: dependente filho sem data de nascimento")
        elif idade_em_meses(pessoa.nascimento, data_entrada) > IDADE_MAXIMA_FILHO_MESES:
            avisos.append(
                f"{pessoa.nome}: dependente filho acima de 23 anos e 11 meses"
            )
    return avisos
