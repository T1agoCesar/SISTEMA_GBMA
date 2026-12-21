"""
Leitura de texto dos arquivos e normalização.

Formatos lidos:
- PDF digital (texto embutido).
- PDF escaneado e imagens (PNG, JPG, JPEG, TIF, BMP) por OCR,
  quando o Tesseract com o idioma português estiver instalado.
- TXT (útil para testes com dados fictícios).
"""

import logging
import os
import shutil
import sys
import unicodedata
from pathlib import Path

from pypdf import PdfReader

try:
    import pytesseract
    from PIL import Image
except ImportError:  # OCR é opcional
    pytesseract = None
    Image = None

try:
    import pypdfium2
except ImportError:  # usado só para OCR de PDF escaneado
    pypdfium2 = None

logging.getLogger("pypdf").setLevel(logging.ERROR)

EXTENSOES_IMAGEM = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
EXTENSOES_ACEITAS = EXTENSOES_IMAGEM | {".pdf", ".txt"}

CAMINHOS_TESSERACT_WINDOWS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
]

# Limite de páginas lidas por OCR em um único PDF escaneado.
MAX_PAGINAS_OCR = 15


# ---------------------------------------------------------------
# Normalização
# ---------------------------------------------------------------

def tirar_acentos(texto):
    """Remove os acentos (á vira a, ç vira c, etc.)."""
    texto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def preparar_texto(texto):
    """
    Minúsculas, sem acentos, símbolos viram espaço e espaços
    padronizados. Devolve com um espaço no início e no fim para
    permitir procurar palavras inteiras com " palavra ".
    """
    texto = tirar_acentos(texto or "").lower()
    texto = "".join(c if c.isalnum() else " " for c in texto)
    return f" {' '.join(texto.split())} "


def contem_expressao(texto_preparado, expressao):
    """Verifica se a expressão (palavras inteiras) está no texto preparado."""
    alvo = preparar_texto(expressao)
    return alvo.strip() != "" and alvo in texto_preparado


# ---------------------------------------------------------------
# OCR
# ---------------------------------------------------------------

def tesseract_embutido():
    """
    Tesseract que acompanha o aplicativo: pasta "tesseract" ao lado do
    GBMA Seguros.exe (ou na pasta do projeto, ao rodar pelo Python).
    """
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent.parent
    for nome in ("tesseract.exe", "tesseract"):
        candidato = base / "tesseract" / nome
        if candidato.is_file():
            return str(candidato)
    return None


def configurar_tesseract(caminho=None):
    """
    Aponta o pytesseract para o executável do Tesseract.
    Ordem: caminho das Configurações, Tesseract embutido no aplicativo,
    Tesseract instalado no computador.
    Devolve True se o OCR ficou disponível.
    """
    if pytesseract is None:
        return False

    candidatos = [caminho, tesseract_embutido(), shutil.which("tesseract")]
    candidatos.extend(CAMINHOS_TESSERACT_WINDOWS)

    for candidato in candidatos:
        if candidato and os.path.isfile(candidato):
            pytesseract.pytesseract.tesseract_cmd = candidato
            tessdata = Path(candidato).resolve().parent / "tessdata"
            if tessdata.is_dir():
                # Garante que o Tesseract use os idiomas da própria pasta.
                os.environ["TESSDATA_PREFIX"] = str(tessdata)
            return True

    return False


def ocr_disponivel():
    """True se o Tesseract está instalado e responde."""
    if pytesseract is None:
        return False
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def _idioma_ocr():
    try:
        idiomas = pytesseract.get_languages(config="")
    except Exception:
        idiomas = []
    return "por" if "por" in idiomas else "eng"


def ocr_imagem(imagem):
    """Lê o texto de uma imagem PIL."""
    imagem = imagem.convert("L")
    # Imagens pequenas (foto de documento) são lidas melhor ampliadas.
    if imagem.width < 1500:
        fator = 1500 / max(imagem.width, 1)
        imagem = imagem.resize(
            (int(imagem.width * fator), int(imagem.height * fator))
        )
    return pytesseract.image_to_string(imagem, lang=_idioma_ocr())


# ---------------------------------------------------------------
# Extração por tipo de arquivo
# ---------------------------------------------------------------

def extrair_texto_pdf(caminho):
    """Texto embutido de um PDF digital ('' se não houver)."""
    leitor = PdfReader(str(caminho))
    partes = []
    for pagina in leitor.pages:
        texto = pagina.extract_text()
        if texto:
            partes.append(texto)
    return "\n".join(partes)


def ocr_pdf(caminho):
    """Lê por OCR as páginas de um PDF escaneado."""
    if pypdfium2 is None or not ocr_disponivel():
        return ""
    documento = pypdfium2.PdfDocument(str(caminho))
    partes = []
    try:
        for indice in range(min(len(documento), MAX_PAGINAS_OCR)):
            imagem = documento[indice].render(scale=2.5).to_pil()
            partes.append(ocr_imagem(imagem))
    finally:
        documento.close()
    return "\n".join(partes)


def ler_txt(caminho):
    """Lê um TXT em UTF-8 e, se falhar, em CP1252 (padrão do Windows)."""
    dados = Path(caminho).read_bytes()
    try:
        return dados.decode("utf-8")
    except UnicodeDecodeError:
        return dados.decode("cp1252", errors="ignore")


def extrair_texto(caminho):
    """
    Devolve (texto, origem). A origem explica como o texto foi lido,
    ou por que não foi possível ler.
    """
    caminho = Path(caminho)
    extensao = caminho.suffix.lower()

    try:
        if extensao == ".txt":
            return ler_txt(caminho), "Texto do TXT"

        if extensao == ".pdf":
            texto = extrair_texto_pdf(caminho)
            if texto.strip():
                return texto, "Texto do PDF"
            if not ocr_disponivel():
                return "", "PDF escaneado: OCR não instalado"
            texto = ocr_pdf(caminho)
            if texto.strip():
                return texto, "OCR do PDF escaneado"
            return "", "PDF sem texto legível"

        if extensao in EXTENSOES_IMAGEM:
            if not ocr_disponivel():
                return "", "Imagem: OCR não instalado"
            with Image.open(caminho) as imagem:
                texto = ocr_imagem(imagem)
            if texto.strip():
                return texto, "OCR da imagem"
            return "", "Imagem sem texto legível"

    except Exception as erro:  # arquivo corrompido, protegido etc.
        return "", f"Erro ao ler: {erro}"

    return "", "Formato não lido"
