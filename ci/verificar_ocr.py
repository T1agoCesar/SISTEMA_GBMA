"""
Verificação usada na geração do aplicativo para Windows: confirma que o
Tesseract embutido lê, em português, uma imagem de documento FICTÍCIO.
Uso: python ci/verificar_ocr.py <caminho do tesseract.exe>
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from gbma import textos  # noqa: E402
from gbma.conferencia import analisar  # noqa: E402

assert textos.configurar_tesseract(sys.argv[1]), "Tesseract não encontrado"
assert textos.ocr_disponivel(), "Tesseract não responde"
idiomas = textos.pytesseract.get_languages(config="")
assert "por" in idiomas, f"Idioma português ausente: {idiomas}"

fontes = [r"C:\Windows\Fonts\arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
fonte = next((ImageFont.truetype(f, 34) for f in fontes if Path(f).exists()), None)

with tempfile.TemporaryDirectory() as pasta:
    imagem = Image.new("RGB", (1400, 560), "white")
    desenho = ImageDraw.Draw(imagem)
    linhas = ["CARTEIRA DE IDENTIDADE", "NOME", "PEDRO HENRIQUE EXEMPLO",
              "FILIAÇÃO", "JOSÉ CARLOS EXEMPLO", "DATA DE NASCIMENTO", "01/02/2010"]
    for i, linha in enumerate(linhas):
        desenho.text((60, 30 + i * 75), linha, fill="black", font=fonte)
    imagem.save(Path(pasta) / "foto.jpg")

    conferencia = analisar([pasta])
    documento = conferencia.documentos[0]
    print("Leitura:", documento.origem_leitura, "| Tipo:", documento.tipo)
    print("Pessoas:", [(p.nome, p.nascimento) for p in conferencia.pessoas])
    assert documento.origem_leitura == "OCR da imagem"
    assert documento.tipo == "RG"
    assert conferencia.pessoas and conferencia.pessoas[0].nome == "PEDRO HENRIQUE EXEMPLO"
    assert str(conferencia.pessoas[0].nascimento) == "2010-02-01"

print("OCR OK")
