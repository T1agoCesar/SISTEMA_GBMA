import unicodedata
from pathlib import Path
from pypdf import PdfReader

# Localização das pastas do projeto
PASTA_PROJETO = Path(__file__).resolve().parent.parent
PASTA_ENTRADA = PASTA_PROJETO / "entrada"

# Palavras-chave expandidas (buscam tanto no nome quanto no texto interno)
CATEGORIAS = {
    "CNPJ": ["cnpj", "cadastro nacional da pessoa juridica"],
    "Contrato social": ["contrato social", "contrato", "clausula primeira"],
    "Documentação de MEI": ["mei", "ccmei", "microempreendedor individual"],
    "Identificação do sócio": ["cnh", "identidade", "rg", "carteira nacional de habilitacao"],
    "eSocial": ["esocial", "recibo de entrega"],
    "FGTS": ["fgts", "fundo de garantia"],
}

# Lista de documentos obrigatórios padrão
DOCS_OBRIGATORIOS = [
    "CNPJ",
    "Identificação do sócio",
    "eSocial",
    "FGTS",
]


def preparar_texto(texto):
    """Deixa o texto em minúsculas, sem acentos e sem símbolos."""
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = texto.lower()
    for simbolo in "_-.":
        texto = texto.replace(simbolo, " ")
    texto = " ".join(texto.split())
    return f" {texto} "


def extrair_texto_pdf(caminho_arquivo):
    """Abre um PDF digital e extrai o texto de todas as páginas."""
    try:
        leitor = PdfReader(caminho_arquivo)
        texto_completo = ""
        for pagina in leitor.pages:
            texto_pagina = pagina.extract_text()
            if texto_pagina:
                texto_completo += texto_pagina + " "
        return texto_completo
    except Exception:
        return ""


def classificar(arquivo):
    """
    Tenta classificar o arquivo em duas etapas:
    1. Pelo nome do arquivo.
    2. Pelo conteúdo interno (se for um arquivo PDF).
    """
    # 1ª Tentativa: Nome do arquivo
    nome_limpo = preparar_texto(arquivo.stem)
    for categoria, palavras in CATEGORIAS.items():
        for palavra in palavras:
            if f" {palavra} " in nome_limpo:
                return categoria, "Nome do arquivo"

    # 2ª Tentativa: Conteúdo interno (apenas PDFs)
    if arquivo.suffix.lower() == ".pdf":
        texto_pdf = extrair_texto_pdf(arquivo)
        if texto_pdf:
            texto_limpo = preparar_texto(texto_pdf)
            for categoria, palavras in CATEGORIAS.items():
                for palavra in palavras:
                    if palavra in texto_limpo:
                        return categoria, "Conteúdo do PDF"

    return None, "Não classificado"


def conferir_pendencias(categorias_encontradas):
    """Verifica quais documentos obrigatórios estão faltando."""
    pendencias = []

    tem_contrato = "Contrato social" in categorias_encontradas
    tem_mei = "Documentação de MEI" in categorias_encontradas

    if not (tem_contrato or tem_mei):
        pendencias.append("Contrato social ou Documentação de MEI")

    for doc in DOCS_OBRIGATORIOS:
        if doc not in categorias_encontradas:
            pendencias.append(doc)

    return pendencias


def listar_documentos():
    print("=" * 45)
    print("       SISTEMA GBMA SEGUROS")
    print("=" * 45)

    if not PASTA_ENTRADA.exists():
        print("A pasta de entrada não foi encontrada.")
        return

    arquivos = sorted(
        arquivo
        for arquivo in PASTA_ENTRADA.iterdir()
        if arquivo.is_file()
    )

    if not arquivos:
        print("Nenhum documento encontrado na pasta de entrada.")
        return

    print(f"Arquivos encontrados: {len(arquivos)}")
    print("-" * 45)

    classificados = 0
    categorias_encontradas = set()

    for arquivo in arquivos:
        categoria, metodo = classificar(arquivo)
        if categoria:
            classificados += 1
            categorias_encontradas.add(categoria)

        print(f"Nome: {arquivo.name}")
        print(f"Tipo: {arquivo.suffix or 'Sem extensão'}")
        print(f"Categoria: {categoria or 'Não classificado'}")
        print(f"Origem do Reconhecimento: {metodo}")
        print("-" * 45)

    nao_classificados = len(arquivos) - classificados
    print(f"Classificados: {classificados}")
    print(f"Não classificados: {nao_classificados}")

    print("\n" + "=" * 45)
    print("       STATUS DA DOCUMENTAÇÃO")
    print("=" * 45)

    pendencias = conferir_pendencias(categorias_encontradas)

    if not pendencias:
        print("STATUS: DOCUMENTAÇÃO COMPLETA!")
        print("A empresa possui todos os documentos obrigatórios.")
    else:
        print("STATUS: PENDÊNCIAS ENCONTRADAS!")
        print("Faltam os seguintes documentos:")
        for item in pendencias:
            print(f"  [X] {item}")
    print("=" * 45)


if __name__ == "__main__":
    listar_documentos()