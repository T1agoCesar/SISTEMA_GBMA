# =============================================
# SISTEMA GBMA SEGUROS - CONFERÊNCIA DE DOCUMENTOS
# Versão 1: apenas LÊ os arquivos e gera relatório.
# Não move, não apaga e não altera nenhum documento.
# =============================================

# Bibliotecas opcionais para leitura de imagens (OCR)
try:
    import pytesseract
    from PIL import Image
except ImportError:
    pytesseract = None
    Image = None

import logging
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from pypdf import PdfReader

# Esconde avisos técnicos da biblioteca de PDF
# (por exemplo: "incorrect startxref pointer").
logging.getLogger("pypdf").setLevel(logging.ERROR)


# =============================================
# CONFIGURAÇÕES DO SISTEMA
# =============================================

PASTA_PROJETO = Path(__file__).resolve().parent.parent
PASTA_ENTRADA = PASTA_PROJETO / "entrada"
PASTA_RELATORIOS = PASTA_PROJETO / "relatorios"
PASTA_LOGS = PASTA_PROJETO / "logs"

# Pasta com as listas de CNAE de cada sindicato (um arquivo .md por sindicato).
PASTA_CNAES = PASTA_PROJETO / "config" / "cnaes"

NOME_GRUPO_AVULSOS = "(arquivos soltos na pasta entrada)"

# Guarda tudo o que aparece na tela para salvar no relatório.
LINHAS_RELATORIO = []


def mostrar(texto=""):
    """Mostra o texto na tela e guarda para o relatório."""
    print(texto)
    LINHAS_RELATORIO.append(texto)


# =============================================
# CATEGORIAS DE DOCUMENTOS
# =============================================

# Palavras usadas para reconhecer pelo NOME do arquivo.
CATEGORIAS_NOME = {
    "Documentação de MEI": [
        "ccmei",
        "microempreendedor individual"
    ],

    "Contrato social": [
        "contrato social",
        "alteracao contratual"
    ],

    "CNPJ": [
        "cnpj",
        "cadastro nacional da pessoa juridica"
    ],

    "Identificação do sócio": [
        "cnh",
        "identidade",
        "rg",
        "carteira nacional de habilitacao"
    ],

    "eSocial": [
        "esocial",
        "recibo de entrega"
    ],

    "FGTS": [
        "fgts",
        "fundo de garantia"
    ],
}

# Expressões mais específicas, usadas para reconhecer pelo
# CONTEÚDO do PDF. Palavras como "cnpj" não servem sozinhas,
# porque aparecem em quase todos os documentos de uma empresa.
CATEGORIAS_CONTEUDO = {
    "Documentação de MEI": [
        "certificado da condicao de microempreendedor individual",
        "ccmei"
    ],

    "Contrato social": [
        "contrato social",
        "alteracao contratual",
        "instrumento particular de constituicao"
    ],

    "CNPJ": [
        "comprovante de inscricao e de situacao cadastral",
        "cadastro nacional da pessoa juridica"
    ],

    "eSocial": [
        "esocial",
        "recibo de entrega"
    ],

    "FGTS": [
        "certificado de regularidade do fgts",
        "fundo de garantia do tempo de servico",
        "fgts"
    ],

    "Identificação do sócio": [
        "carteira nacional de habilitacao",
        "registro geral",
        "carteira de identidade"
    ],
}

NOMES_TIPO_EMPRESA = {
    "MEI": "MEI",
    "NORMAL": "NORMAL (com contrato social)",
    "CONFLICT": "CONFLITO (CCMEI e contrato social juntos)",
    "UNIDENTIFIED": "NÃO IDENTIFICADO",
}


# =============================================
# PREPARAÇÃO DOS TEXTOS
# =============================================

def tirar_acentos(texto):
    """Remove os acentos (á vira a, ç vira c, etc.)."""

    texto = unicodedata.normalize("NFD", texto)

    return "".join(
        c for c in texto
        if unicodedata.category(c) != "Mn"
    )


def preparar_texto(texto):
    """
    Deixa o texto em minúsculas,
    sem acentos e com espaços padronizados.
    """

    texto = tirar_acentos(texto)

    texto = texto.lower()

    # Troca qualquer símbolo (_ - . : , / etc.) por espaço,
    # para que "CNPJ:" seja reconhecido como a palavra "cnpj".
    texto = "".join(
        c if c.isalnum() else " "
        for c in texto
    )

    texto = " ".join(texto.split())

    return f" {texto} "


def buscar_categorias(texto_limpo, dicionario):
    """
    Devolve a lista de categorias cujas palavras
    aparecem no texto, na ordem do dicionário.
    """

    encontradas = []

    for categoria, palavras in dicionario.items():

        for palavra in palavras:

            if preparar_texto(palavra) in texto_limpo:
                encontradas.append(categoria)
                break

    return encontradas


# =============================================
# EXTRAÇÃO DE TEXTO DOS PDFs
# =============================================

def extrair_texto_pdf(caminho_arquivo):
    """
    Abre um PDF digital e extrai
    o texto de todas as páginas.
    """

    try:
        leitor = PdfReader(caminho_arquivo)

        texto_completo = ""

        for pagina in leitor.pages:

            texto_pagina = pagina.extract_text()

            if texto_pagina:
                texto_completo += texto_pagina + " "

        return texto_completo

    except Exception as erro:
        mostrar(
            f"Erro ao ler PDF {caminho_arquivo.name}: {erro}"
        )

        return ""


def extrair_texto_para_cnae(caminho_arquivo):
    """
    Devolve o texto de um arquivo para procurar o CNAE.
    Aceita PDF digital e também arquivo .txt
    (o .txt serve para testar com dados fictícios).
    """

    extensao = caminho_arquivo.suffix.lower()

    if extensao == ".pdf":
        return extrair_texto_pdf(caminho_arquivo)

    if extensao == ".txt":
        try:
            return caminho_arquivo.read_text(
                encoding="utf-8", errors="ignore"
            )
        except Exception as erro:
            mostrar(
                f"Erro ao ler TXT {caminho_arquivo.name}: {erro}"
            )
            return ""

    return ""


# =============================================
# CLASSIFICAÇÃO DOS DOCUMENTOS
# =============================================

def classificar(arquivo):
    """
    Tenta classificar o arquivo em duas etapas:

    1. Pelo nome do arquivo.
    2. Pelo conteúdo interno, se for PDF com texto.

    Devolve (categoria, origem). Se não conseguir,
    a categoria é None e a origem explica o motivo.
    """

    # Primeira tentativa: nome do arquivo

    nome_limpo = preparar_texto(arquivo.stem)
    por_nome = buscar_categorias(nome_limpo, CATEGORIAS_NOME)

    if por_nome:
        return por_nome[0], "Nome do arquivo"

    # Segunda tentativa: conteúdo interno do PDF

    if arquivo.suffix.lower() == ".pdf":

        texto_pdf = extrair_texto_pdf(arquivo)

        if not texto_pdf.strip():
            return None, "PDF sem texto legível (escaneado?)"

        texto_limpo = preparar_texto(texto_pdf)

        # 2a. Expressões específicas

        por_conteudo = buscar_categorias(
            texto_limpo, CATEGORIAS_CONTEUDO
        )

        if por_conteudo:
            return por_conteudo[0], "Conteúdo do PDF"

        # 2b. Palavras genéricas: só aceita se for uma única categoria

        genericas = buscar_categorias(texto_limpo, CATEGORIAS_NOME)

        if len(genericas) == 1:
            return (
                genericas[0],
                "Conteúdo do PDF (palavra genérica: confira)",
            )

        if len(genericas) > 1:
            return None, "Conteúdo do PDF ambíguo"

    return None, "Não classificado"


# =============================================
# CONFERÊNCIA DE DOCUMENTOS OBRIGATÓRIOS
# =============================================

def identificar_tipo_empresa(categorias_encontradas):
    """
    Identifica o tipo somente quando há documento que o comprove.
    """

    tem_ccmei = "Documentação de MEI" in categorias_encontradas
    tem_contrato_social = "Contrato social" in categorias_encontradas

    if tem_ccmei and tem_contrato_social:
        return "CONFLICT"

    if tem_ccmei:
        return "MEI"

    if tem_contrato_social:
        return "NORMAL"

    return "UNIDENTIFIED"


def conferir_pendencias(categorias_encontradas, tipo_empresa):
    """
    Verifica os documentos obrigatórios
    conforme o tipo da empresa.

    ATENÇÃO: esta lista ainda NÃO foi confirmada como oficial
    com a equipe de Implantação.

    MEI:
    - CNPJ
    - CCMEI
    - Identificação do sócio/titular
    - eSocial
    - FGTS

    NORMAL:
    - CNPJ
    - Contrato social
    - Identificação do sócio
    - eSocial
    - FGTS
    """

    pendencias = []
    documentos_gerais = [
        "CNPJ",
        "Identificação do sócio",
        "eSocial",
        "FGTS",
    ]

    for documento in documentos_gerais:

        if documento not in categorias_encontradas:
            pendencias.append(documento)

    if tipo_empresa == "MEI":

        if "Documentação de MEI" not in categorias_encontradas:
            pendencias.append("CCMEI")

    elif tipo_empresa == "NORMAL":

        if "Contrato social" not in categorias_encontradas:
            pendencias.append("Contrato social")

    # Para tipo desconhecido ou conflitante, não se presume qual
    # documento específico da empresa é obrigatório.

    return pendencias


def determinar_status_documentacao(
    tipo_empresa, pendencias, quantidade_nao_classificados
):
    """
    Retorna o status final sem aprovar casos inconclusivos ou pendentes.
    """

    if tipo_empresa == "CONFLICT":
        return "CONFLITO ENTRE DOCUMENTOS: REVISÃO MANUAL NECESSÁRIA"

    if tipo_empresa == "UNIDENTIFIED":
        return "TIPO DE EMPRESA NÃO IDENTIFICADO: REVISÃO MANUAL NECESSÁRIA"

    if pendencias:
        return "DOCUMENTAÇÃO PENDENTE"

    if quantidade_nao_classificados:
        return (
            "OBRIGATÓRIOS RECONHECIDOS, MAS HÁ ARQUIVOS "
            "PARA REVISÃO MANUAL"
        )

    return "DOCUMENTAÇÃO COMPLETA (reconhecimento automático: confira)"


# =============================================
# SUGESTÃO DE SINDICATO PELO CNAE PRINCIPAL
# =============================================
#
# Regras (confirmadas pelo usuário):
# - Vale SOMENTE o CNAE principal do cartão CNPJ.
#   Os CNAEs secundários nunca são usados.
# - O resultado é sempre uma SUGESTÃO, para um humano conferir.
# - Se o CNAE estiver em mais de uma lista, ou em nenhuma,
#   o sistema pede revisão manual e NÃO escolhe um sindicato.

# Um CNAE escrito como na lista do sindicato: 5611-2/01
PADRAO_CNAE_LISTA = re.compile(
    r"^\s*\*\s+\*\*(\d{4})-(\d)/(\d{2})\*\*"
)

# Um CNAE escrito como no cartão CNPJ: 56.11-2-01
# (aceita também variações de pontuação e espaços)
PADRAO_CNAE_CARTAO = re.compile(
    r"(\d{2})\s*\.?\s*(\d{2})\s*-?\s*(\d)\s*[-/]?\s*(\d{2})"
)

# Nome do sindicato no título da lista, por exemplo "SINTRAH-PE"
PADRAO_NOME_SINDICATO = re.compile(r"\b([A-Z]{4,}-PE)\b")


def formatar_cnae(sete_digitos):
    """Transforma '5611201' em '5611-2/01' (forma da lista)."""

    d = sete_digitos

    return f"{d[0:4]}-{d[4]}/{d[5:7]}"


def carregar_listas_sindicatos(pasta=PASTA_CNAES):
    """
    Lê os arquivos .md da pasta config/cnaes.

    Devolve um dicionário: nome do sindicato -> conjunto de CNAEs
    (cada CNAE com 7 dígitos, sem pontuação, ex.: "5611201").

    Só são lidos os CNAEs que aparecem nos itens da lista
    (linhas que começam com "* **0000-0/00**"). CNAEs citados
    nas notas e resumos do arquivo são ignorados.
    """

    listas = {}

    if not pasta.exists():
        return listas

    for arquivo in sorted(pasta.glob("*.md")):

        texto = arquivo.read_text(encoding="utf-8", errors="ignore")
        linhas = texto.splitlines()

        # Nome do sindicato: procurado no título (primeira linha).
        # Se não achar, usa o nome do arquivo.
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
    """
    Procura no texto do cartão CNPJ o código do CNAE principal.

    Procura logo depois do título
    "CÓDIGO E DESCRIÇÃO DA ATIVIDADE ECONÔMICA PRINCIPAL"
    e para antes do bloco das atividades SECUNDÁRIAS.

    Devolve o CNAE com 7 dígitos (ex.: "5611201") ou None.
    """

    texto = tirar_acentos(texto).upper()

    titulo = "ATIVIDADE ECONOMICA PRINCIPAL"
    posicao = texto.find(titulo)

    if posicao == -1:
        return None

    trecho = texto[posicao + len(titulo):]

    # Corta o trecho onde começam as atividades secundárias.
    fim = trecho.find("SECUNDARIA")

    if fim != -1:
        trecho = trecho[:fim]

    achado = PADRAO_CNAE_CARTAO.search(trecho)

    if not achado:
        return None

    return "".join(achado.groups())


def sugerir_sindicato(cnae, listas):
    """
    Compara o CNAE principal com as listas dos sindicatos.

    Devolve (sindicato_sugerido, mensagem).
    sindicato_sugerido é None quando precisa de revisão manual.
    """

    if not listas:
        return None, (
            "Nenhuma lista de CNAE encontrada em config/cnaes: "
            "REVISÃO MANUAL"
        )

    if cnae is None:
        return None, (
            "CNAE principal não encontrado no cartão CNPJ: "
            "REVISÃO MANUAL"
        )

    encontrados = [
        nome for nome, cnaes in listas.items() if cnae in cnaes
    ]

    if len(encontrados) == 1:
        return encontrados[0], (
            f"SUGESTÃO: {encontrados[0]} (confira antes de usar)"
        )

    if len(encontrados) > 1:
        return None, (
            "CNAE está em mais de uma lista ("
            + ", ".join(encontrados)
            + "): REVISÃO MANUAL"
        )

    return None, "CNAE não está em nenhuma lista: REVISÃO MANUAL"


def analisar_sindicato(arquivos_cnpj, listas):
    """
    Lê o CNAE principal dos arquivos classificados como CNPJ
    e devolve (cnae, sindicato_sugerido, mensagem).
    """

    if not arquivos_cnpj:
        return None, None, (
            "Cartão CNPJ não reconhecido: REVISÃO MANUAL"
        )

    cnaes_lidos = set()

    for arquivo in arquivos_cnpj:

        cnae = ler_cnae_principal(extrair_texto_para_cnae(arquivo))

        if cnae:
            cnaes_lidos.add(cnae)

    if len(cnaes_lidos) > 1:
        return None, None, (
            "Os arquivos de CNPJ mostram CNAEs principais diferentes ("
            + ", ".join(formatar_cnae(c) for c in sorted(cnaes_lidos))
            + "): REVISÃO MANUAL"
        )

    cnae = cnaes_lidos.pop() if cnaes_lidos else None
    sindicato, mensagem = sugerir_sindicato(cnae, listas)

    return cnae, sindicato, mensagem


# =============================================
# ANÁLISE DE UMA EMPRESA (UM CONJUNTO DE ARQUIVOS)
# =============================================

def analisar_empresa(nome_empresa, arquivos, listas_sindicatos):
    """
    Classifica os arquivos de UMA empresa, confere as pendências
    e mostra o resultado. Devolve um resumo para o quadro final.
    """

    mostrar("=" * 45)
    mostrar(f"EMPRESA: {nome_empresa}")
    mostrar("=" * 45)
    mostrar(f"Arquivos encontrados: {len(arquivos)}")
    mostrar("-" * 45)

    classificados = 0
    categorias_encontradas = set()
    arquivos_nao_classificados = []
    arquivos_cnpj = []

    # Classificação individual dos arquivos

    for arquivo in arquivos:

        categoria, metodo = classificar(arquivo)

        if categoria:
            classificados += 1
            categorias_encontradas.add(categoria)
        else:
            arquivos_nao_classificados.append(arquivo)

        if categoria == "CNPJ":
            arquivos_cnpj.append(arquivo)

        mostrar(f"Nome: {arquivo.name}")
        mostrar(f"Tipo: {arquivo.suffix or 'Sem extensão'}")
        mostrar(f"Categoria: {categoria or 'Não classificado'}")
        mostrar(f"Origem do Reconhecimento: {metodo}")
        mostrar("-" * 45)

    nao_classificados = len(arquivos) - classificados

    mostrar(f"Classificados: {classificados}")
    mostrar(f"Não classificados: {nao_classificados}")

    tipo_empresa = identificar_tipo_empresa(categorias_encontradas)
    pendencias = conferir_pendencias(categorias_encontradas, tipo_empresa)
    status = determinar_status_documentacao(
        tipo_empresa,
        pendencias,
        nao_classificados,
    )

    mostrar()
    mostrar("--- STATUS DA DOCUMENTAÇÃO ---")
    mostrar(
        "Tipo de empresa detectado: "
        f"{NOMES_TIPO_EMPRESA[tipo_empresa]}"
    )
    mostrar("Evidências para identificação:")

    evidencias = []

    if "Documentação de MEI" in categorias_encontradas:
        evidencias.append("CCMEI reconhecido")

    if "Contrato social" in categorias_encontradas:
        evidencias.append("Contrato Social reconhecido")

    if evidencias:

        for evidencia in evidencias:
            mostrar(f"  [OK] {evidencia}")

    else:

        mostrar(
            "  Nenhuma evidência encontrada; a ausência dos documentos "
            "não determina o tipo da empresa."
        )

    mostrar()
    mostrar("Categorias reconhecidas:")

    if categorias_encontradas:

        for categoria in sorted(categorias_encontradas):
            mostrar(f"  [OK] {categoria}")

    else:

        mostrar("  Nenhuma")

    mostrar()
    mostrar("Documentos obrigatórios pendentes:")

    if pendencias:

        for item in pendencias:
            mostrar(f"  [X] {item}")

    else:

        mostrar("  Nenhum")

    mostrar()
    mostrar(f"STATUS: {status}")

    if tipo_empresa == "UNIDENTIFIED":
        mostrar(
            "É necessária revisão manual para identificar o tipo e "
            "confirmar o documento específico exigido."
        )

    elif tipo_empresa == "CONFLICT":
        mostrar(
            "CCMEI e Contrato Social foram reconhecidos. "
            "Verifique os documentos manualmente."
        )

    if arquivos_nao_classificados:

        mostrar()
        mostrar("Arquivos não classificados para revisão manual:")

        for arquivo in arquivos_nao_classificados:
            mostrar(f"  [!] {arquivo.name}")

    # Sindicato

    cnae, sindicato, mensagem_sindicato = analisar_sindicato(
        arquivos_cnpj, listas_sindicatos
    )

    mostrar()
    mostrar("--- SINDICATO ---")
    mostrar(
        "CNAE principal (cartão CNPJ): "
        f"{formatar_cnae(cnae) if cnae else 'não encontrado'}"
    )
    mostrar(f"Sindicato: {mensagem_sindicato}")
    mostrar()

    return {
        "empresa": nome_empresa,
        "arquivos": len(arquivos),
        "tipo": NOMES_TIPO_EMPRESA[tipo_empresa],
        "status": status,
        "pendencias": pendencias,
        "cnae": cnae,
        "sindicato": sindicato,
        "mensagem_sindicato": mensagem_sindicato,
    }


# =============================================
# RELATÓRIO E HISTÓRICO
# =============================================

def salvar_relatorio():
    """Salva o que apareceu na tela em um arquivo da pasta relatorios."""

    PASTA_RELATORIOS.mkdir(exist_ok=True)

    agora = datetime.now()
    nome = f"relatorio_{agora:%Y-%m-%d_%H%M%S}.txt"
    caminho = PASTA_RELATORIOS / nome

    caminho.write_text(
        "\n".join(LINHAS_RELATORIO),
        encoding="utf-8",
    )

    return caminho


def registrar_historico(total_empresas, total_arquivos, caminho_relatorio):
    """
    Acrescenta uma linha no arquivo logs/historico.log.
    Não grava nomes de empresas nem de arquivos.
    """

    PASTA_LOGS.mkdir(exist_ok=True)

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    linha = (
        f"{agora} | empresas: {total_empresas} | "
        f"arquivos: {total_arquivos} | "
        f"relatório: {caminho_relatorio.name}"
    )

    with open(
        PASTA_LOGS / "historico.log", "a", encoding="utf-8"
    ) as arquivo_log:
        arquivo_log.write(linha + "\n")


# =============================================
# EXECUÇÃO DO SISTEMA
# =============================================

def listar_arquivos(pasta):
    """Lista os arquivos (não pastas) de uma pasta, em ordem."""

    return sorted(
        item for item in pasta.iterdir() if item.is_file()
    )


def executar_sistema():

    mostrar("=" * 45)
    mostrar("       SISTEMA GBMA SEGUROS")
    mostrar("=" * 45)
    mostrar(f"Data e hora: {datetime.now():%d/%m/%Y %H:%M:%S}")
    mostrar(
        "Apoio à conferência: o resultado é automático. "
        "Confira os documentos."
    )
    mostrar(
        "O sistema não lê imagens nem PDFs escaneados, e a lista de "
        "documentos obrigatórios ainda não foi confirmada como oficial."
    )
    mostrar()

    # Listas de CNAE dos sindicatos

    listas_sindicatos = carregar_listas_sindicatos()

    if listas_sindicatos:
        mostrar("Listas de sindicatos carregadas:")

        for nome, cnaes in listas_sindicatos.items():
            mostrar(f"  {nome}: {len(cnaes)} CNAEs")

    else:
        mostrar(
            "ATENÇÃO: nenhuma lista de CNAE encontrada em "
            f"{PASTA_CNAES}. O sindicato não será sugerido."
        )

    mostrar()

    if not PASTA_ENTRADA.exists():

        mostrar("A pasta de entrada não foi encontrada.")
        return

    # Cada subpasta de "entrada" é uma empresa.
    # Arquivos soltos em "entrada" formam um grupo à parte.

    grupos = []

    for subpasta in sorted(
        item for item in PASTA_ENTRADA.iterdir() if item.is_dir()
    ):
        arquivos = listar_arquivos(subpasta)

        if arquivos:
            grupos.append((subpasta.name, arquivos))

    avulsos = listar_arquivos(PASTA_ENTRADA)

    if avulsos:
        grupos.append((NOME_GRUPO_AVULSOS, avulsos))

    if not grupos:

        mostrar("Nenhum documento encontrado na pasta de entrada.")
        return

    resumos = []

    for nome_empresa, arquivos in grupos:
        resumos.append(
            analisar_empresa(nome_empresa, arquivos, listas_sindicatos)
        )

    # Quadro final

    mostrar("=" * 45)
    mostrar("       RESUMO GERAL")
    mostrar("=" * 45)

    for resumo in resumos:

        mostrar(f"- {resumo['empresa']}")
        mostrar(f"    Arquivos: {resumo['arquivos']}")
        mostrar(f"    Tipo: {resumo['tipo']}")
        mostrar(f"    Status: {resumo['status']}")

        if resumo["pendencias"]:
            mostrar(
                "    Pendentes: " + ", ".join(resumo["pendencias"])
            )

        mostrar(f"    Sindicato: {resumo['mensagem_sindicato']}")

    mostrar("=" * 45)

    total_arquivos = sum(resumo["arquivos"] for resumo in resumos)

    caminho = salvar_relatorio()
    registrar_historico(len(resumos), total_arquivos, caminho)

    print(f"\nRelatório salvo em: {caminho}")


if __name__ == "__main__":

    executar_sistema()
