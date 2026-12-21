"""
Montagem da pasta final:

<NOME DA EMPRESA> - <CNPJ>/
    EMPRESA/
        DADOS DA EMPRESA.docx      (nome, CNPJ, vigência, vidas, sindicato)
        CARTAO CNPJ.pdf, CCMEI.pdf ou CONTRATO SOCIAL.pdf,
        RG/CNH do proprietário, eSocial, FGTS
    BENEFICIARIOS/
        01 - NOME - TITULAR DONO/
        02 - NOME - DEPENDENTE FILHO/
        ...
    REVISAR/                       (só se houver algo não resolvido)

Os arquivos originais são COPIADOS: nada é movido nem apagado.
"""

import re
import shutil
from datetime import datetime
from pathlib import Path

from . import documentos as doc
from . import pessoas as pes
from .textos import tirar_acentos

ARQUIVO_WORD = "DADOS DA EMPRESA.docx"
GERADO = None  # marca, no plano, o arquivo Word que será criado


def nome_seguro(texto, limite=80):
    """Nome válido para pasta/arquivo no Windows."""
    texto = re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", texto or "")
    texto = " ".join(texto.split()).strip(" .")
    return texto[:limite].strip(" .") or "SEM NOME"


def nome_pasta_raiz(conferencia):
    digitos = "".join(c for c in conferencia.cnpj if c.isdigit())
    nome = conferencia.empresa_nome.strip() or "EMPRESA SEM NOME"
    return nome_seguro(f"{nome} - {digitos}" if digitos else nome, 120)


def ordenar_pessoas(conferencia):
    """Titulares (donos primeiro) e, logo depois de cada um, seus dependentes."""
    ordem = []
    donos = [p for p in conferencia.pessoas if p.papel == pes.TITULAR_DONO]
    funcionarios = [p for p in conferencia.pessoas if p.papel == pes.TITULAR_FUNCIONARIO]
    for titular in donos + funcionarios:
        ordem.append(titular)
        for papel in (pes.DEPENDENTE_CONJUGE, pes.DEPENDENTE_FILHO):
            ordem.extend(
                p for p in conferencia.pessoas
                if p.papel == papel and p.titular_id == titular.id
            )
    ordem.extend(p for p in conferencia.pessoas if p.conta_como_vida and p not in ordem)
    return ordem


def montar_plano(conferencia):
    """
    Devolve a lista [(caminho relativo de destino, arquivo de origem)].
    A origem GERADO indica o Word que será criado.
    """
    plano = []
    usados = set()

    def adicionar(pasta, tipo, origem):
        base = doc.NOMES_ARQUIVO.get(tipo, "ARQUIVO")
        extensao = origem.suffix.lower() if origem else ".docx"
        destino = Path(pasta) / f"{base}{extensao}"
        contador = 2
        while destino.as_posix().upper() in usados:
            destino = Path(pasta) / f"{base} ({contador}){extensao}"
            contador += 1
        usados.add(destino.as_posix().upper())
        plano.append((destino, origem))

    plano.append((Path("EMPRESA") / ARQUIVO_WORD, GERADO))
    usados.add((Path("EMPRESA") / ARQUIVO_WORD).as_posix().upper())

    donos = {p.id for p in conferencia.pessoas if p.papel == pes.TITULAR_DONO}

    # EMPRESA
    for d in conferencia.documentos:
        if d.tipo in doc.TIPOS_EMPRESA:
            adicionar("EMPRESA", d.tipo, d.caminho)
        elif d.pessoa_id in donos and d.tipo in doc.TIPOS_IDENTIDADE:
            dono = conferencia.pessoa(d.pessoa_id)
            pasta = "EMPRESA"
            base_tipo = d.tipo
            # identifica de quem é, se houver mais de um sócio
            destino_nome = f"{doc.NOMES_ARQUIVO[base_tipo]} PROPRIETARIO {dono.nome}"
            destino = Path(pasta) / f"{nome_seguro(destino_nome)}{d.caminho.suffix.lower()}"
            contador = 2
            while destino.as_posix().upper() in usados:
                destino = Path(pasta) / f"{nome_seguro(destino_nome)} ({contador}){d.caminho.suffix.lower()}"
                contador += 1
            usados.add(destino.as_posix().upper())
            plano.append((destino, d.caminho))

    # BENEFICIARIOS
    for numero, pessoa in enumerate(ordenar_pessoas(conferencia), start=1):
        pasta = Path("BENEFICIARIOS") / nome_seguro(
            f"{numero:02d} - {pessoa.nome} - {pes.PASTA_PAPEIS[pessoa.papel]}"
        )
        for d in conferencia.documentos:
            if d.pessoa_id == pessoa.id and d.tipo not in doc.TIPOS_EMPRESA:
                adicionar(pasta, d.tipo, d.caminho)

    # REVISAR
    for pessoa in conferencia.pessoas:
        if pessoa.conta_como_vida:
            continue
        pasta = Path("REVISAR") / nome_seguro(pessoa.nome)
        for d in conferencia.documentos:
            if d.pessoa_id == pessoa.id and d.tipo not in doc.TIPOS_EMPRESA:
                adicionar(pasta, d.tipo, d.caminho)

    for d in conferencia.documentos:
        if d.tipo in doc.TIPOS_EMPRESA:
            continue
        sem_pessoa = d.pessoa_id is None or conferencia.pessoa(d.pessoa_id) is None
        if sem_pessoa:
            pasta = Path("REVISAR")
            destino = pasta / nome_seguro(d.caminho.name, 120)
            contador = 2
            while destino.as_posix().upper() in usados:
                destino = pasta / f"{nome_seguro(d.caminho.stem)} ({contador}){d.caminho.suffix}"
                contador += 1
            usados.add(destino.as_posix().upper())
            plano.append((destino, d.caminho))

    return plano


def gerar_word(conferencia, destino):
    """Cria o DADOS DA EMPRESA.docx no modelo pedido pela GBMA."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt, RGBColor

    documento = Document()
    estilo = documento.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(12)

    titulo = documento.add_paragraph()
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = titulo.add_run("DADOS DA EMPRESA")
    run.bold = True
    run.font.size = Pt(16)
    run.font.color.rgb = RGBColor(0x1F, 0x4E, 0xB4)

    linhas = [
        ("NOME DA EMPRESA", conferencia.empresa_nome.strip() or "A DEFINIR"),
        ("CNPJ", conferencia.cnpj.strip() or "A DEFINIR"),
        ("VIGÊNCIA", conferencia.vigencia_texto),
        ("VIDAS", str(conferencia.vidas)),
        ("SINDICATO", conferencia.sindicato.strip() or "A DEFINIR"),
    ]
    tabela = documento.add_table(rows=0, cols=2)
    tabela.style = "Table Grid"
    for rotulo, valor in linhas:
        celulas = tabela.add_row().cells
        celulas[0].text = ""
        r = celulas[0].paragraphs[0].add_run(rotulo)
        r.bold = True
        celulas[1].text = valor

    documento.save(str(destino))


def gerar_pasta(conferencia, pasta_destino, gerar_zip=True):
    """
    Cria a pasta final dentro de pasta_destino.
    Devolve (caminho da pasta, caminho do zip ou None).
    """
    pasta_destino = Path(pasta_destino)
    raiz = pasta_destino / nome_pasta_raiz(conferencia)
    if raiz.exists():
        raiz = pasta_destino / f"{raiz.name} ({datetime.now():%Y-%m-%d %H%M%S})"

    for relativo, origem in montar_plano(conferencia):
        destino = raiz / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        if origem is GERADO:
            gerar_word(conferencia, destino)
        else:
            shutil.copy2(origem, destino)

    caminho_zip = None
    if gerar_zip:
        caminho_zip = Path(shutil.make_archive(str(raiz), "zip", root_dir=raiz.parent, base_dir=raiz.name))
    return raiz, caminho_zip
