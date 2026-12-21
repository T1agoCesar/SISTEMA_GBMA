"""
Aplicativo de computador da GBMA Seguros (interface gráfica).

Fluxo:
1. Nova conferência: o usuário arrasta os documentos (ou seleciona).
2. O sistema lê, identifica e separa tudo.
3. Conferência: o usuário confere e corrige os dados.
4. Confirmar: a pasta organizada (e o .zip) é gerada para download.
"""

import sys
from datetime import date
from pathlib import Path

from PySide6.QtCore import QDate, QObject, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDateEdit,
    QFileDialog, QFrame, QGridLayout, QHBoxLayout, QHeaderView,
    QInputDialog, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QProgressBar, QPushButton, QSplitter, QStackedWidget, QTableWidget,
    QTableWidgetItem, QTabWidget, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)

from . import __version__
from . import documentos as doc
from . import empresa as emp
from . import pessoas as pes
from . import preferencias, saida
from .conferencia import analisar, listar_arquivos
from .sindicatos import PASTA_CNAES_PADRAO, carregar_listas_sindicatos
from .textos import configurar_tesseract, ocr_disponivel

AZUL = "#2f7bff"

ESTILO = f"""
* {{ font-family: "Segoe UI", "Inter", Arial, sans-serif; font-size: 13px; color: #dbe4f5; }}
QMainWindow, #raiz {{ background: #0a0f1c; }}
#lateral {{ background: #070b15; border-right: 1px solid #16213a; }}
#logo {{ font-size: 20px; font-weight: 800; color: #ffffff; padding: 4px 6px 18px 6px; }}
#versao {{ color: #4d5a76; font-size: 11px; padding-left: 6px; }}
QPushButton#nav {{ text-align: left; padding: 10px 12px; border: none; border-radius: 7px;
    color: #8b98b3; background: transparent; font-size: 14px; }}
QPushButton#nav:hover {{ background: #0f1a33; color: #ffffff; }}
QPushButton#nav:checked {{ background: #13244a; color: #ffffff; border-left: 3px solid {AZUL}; }}
#titulo {{ font-size: 22px; font-weight: 700; color: #ffffff; }}
#subtitulo {{ color: #7d8aa6; }}
#zona {{ border: 2px dashed {AZUL}; border-radius: 14px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #0f1a33, stop:1 #0a1226); }}
#zona[ativa="true"] {{ background: #13244a; }}
#icone {{ font-size: 30px; color: {AZUL}; background: #13244a; border-radius: 32px;
    min-width: 64px; max-width: 64px; min-height: 64px; max-height: 64px; }}
#zonaTitulo {{ font-size: 17px; font-weight: 600; color: #ffffff; }}
QPushButton {{ background: {AZUL}; color: #ffffff; border: none; border-radius: 8px;
    padding: 9px 18px; font-weight: 600; }}
QPushButton:hover {{ background: #4a8dff; }}
QPushButton:disabled {{ background: #23314f; color: #6b7894; }}
QPushButton[tipo="secundario"] {{ background: transparent; border: 1px solid #33456d; color: #b9c6e0; }}
QPushButton[tipo="secundario"]:hover {{ background: #13244a; }}
QPushButton[tipo="confirmar"] {{ background: #1f9d62; }}
QPushButton[tipo="confirmar"]:hover {{ background: #25b571; }}
#card {{ background: #101a30; border: 1px solid #1b2a4a; border-radius: 10px; }}
#cardRotulo {{ color: #7d8aa6; font-size: 11px; font-weight: 600; letter-spacing: 1px; }}
#cardValor {{ color: #ffffff; font-size: 17px; font-weight: 700; }}
#cardNota {{ color: #ffb547; font-size: 11.5px; }}
#cardNotaNeutra {{ color: #7d8aa6; font-size: 11.5px; }}
#painel {{ background: #0d1529; border: 1px solid #1b2a4a; border-radius: 10px; }}
QLineEdit, QComboBox, QDateEdit {{ background: #0a1226; border: 1px solid #23365e; border-radius: 6px;
    padding: 5px 8px; color: #ffffff; selection-background-color: {AZUL}; }}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus {{ border: 1px solid {AZUL}; }}
#card QLineEdit, #card QComboBox, #card QDateEdit {{ font-size: 14px; font-weight: 700; }}
QComboBox QAbstractItemView {{ background: #101a30; border: 1px solid #23365e; selection-background-color: #13244a; }}
QTableWidget, QTreeWidget {{ background: #0d1529; border: none; gridline-color: #16213a;
    alternate-background-color: #0f1830; selection-background-color: #13244a; }}
QHeaderView::section {{ background: #0d1529; color: #7d8aa6; border: none;
    border-bottom: 1px solid #1b2a4a; padding: 7px 6px; font-weight: 600; }}
QTableWidget QComboBox, QTableWidget QLineEdit {{ padding: 2px 6px; }}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{ background: transparent; color: #7d8aa6; padding: 8px 16px; border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: #ffffff; border-bottom: 2px solid {AZUL}; }}
#alerta {{ background: #2a1f0a; border: 1px solid #5a4313; color: #ffd38a; border-radius: 8px; padding: 9px 12px; }}
#ok {{ background: #0f3a28; border: 1px solid #1d6b48; color: #7ce3b0; border-radius: 8px; padding: 9px 12px; }}
QProgressBar {{ background: #101a30; border: 1px solid #1b2a4a; border-radius: 6px; height: 14px; text-align: center; }}
QProgressBar::chunk {{ background: {AZUL}; border-radius: 6px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: #23365e; border-radius: 5px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QSplitter::handle {{ background: transparent; }}
QCheckBox::indicator {{ width: 16px; height: 16px; }}
QMessageBox, QInputDialog {{ background: #101a30; }}
QToolTip {{ background: #101a30; color: #ffffff; border: 1px solid #23365e; }}
"""

COR_SITUACAO = {
    "ok": ("#0f3a28", "#4fd394"),
    "aviso": ("#3d2c0c", "#ffb547"),
    "erro": ("#3d1416", "#ff6b6b"),
}


def botao(texto, tipo=None, acao=None):
    b = QPushButton(texto)
    b.setCursor(Qt.PointingHandCursor)
    if tipo:
        b.setProperty("tipo", tipo)
    if acao:
        b.clicked.connect(acao)
    return b


def rotulo(texto, nome=None, quebra=False):
    r = QLabel(texto)
    if nome:
        r.setObjectName(nome)
    r.setWordWrap(quebra)
    return r


def item_tabela(texto, editavel=False, cor=None):
    item = QTableWidgetItem(texto)
    if not editavel:
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
    if cor:
        item.setForeground(QColor(cor))
    return item


def tabela(colunas):
    t = QTableWidget(0, len(colunas))
    t.setHorizontalHeaderLabels(colunas)
    t.verticalHeader().setVisible(False)
    t.setAlternatingRowColors(True)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setShowGrid(False)
    t.horizontalHeader().setHighlightSections(False)
    t.verticalHeader().setDefaultSectionSize(36)
    return t


def abrir_no_sistema(caminho):
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(caminho)))


class Card(QFrame):
    """Cartão de resumo: rótulo pequeno + valor (ou campo editável) + nota."""

    def __init__(self, titulo, conteudo=None):
        super().__init__()
        self.setObjectName("card")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(5)
        layout.addWidget(rotulo(titulo.upper(), "cardRotulo"))
        self.valor = conteudo or rotulo("", "cardValor")
        layout.addWidget(self.valor)
        self.nota = rotulo("", "cardNotaNeutra", quebra=True)
        layout.addWidget(self.nota)
        layout.addStretch()

    def definir_nota(self, texto, alerta=False):
        self.nota.setText(texto)
        self.nota.setObjectName("cardNota" if alerta else "cardNotaNeutra")
        self.nota.style().unpolish(self.nota)
        self.nota.style().polish(self.nota)


# ===================================================================
# Leitura em segundo plano (o OCR pode levar alguns segundos)
# ===================================================================

class Trabalhador(QObject):
    progresso = Signal(int, int, str)
    concluido = Signal(object)
    falhou = Signal(str)

    def __init__(self, caminhos):
        super().__init__()
        self.caminhos = caminhos

    def executar(self):
        try:
            conferencia = analisar(
                self.caminhos,
                progresso=lambda i, n, nome: self.progresso.emit(i, n, nome),
            )
            self.concluido.emit(conferencia)
        except Exception as erro:  # mostra o erro em vez de fechar o programa
            self.falhou.emit(str(erro))


# ===================================================================
# Tela 1: Nova conferência
# ===================================================================

class ZonaArrastar(QFrame):
    arquivos_soltos = Signal(list)

    def __init__(self):
        super().__init__()
        self.setObjectName("zona")
        self.setAcceptDrops(True)
        self.setMinimumHeight(260)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(12)

        icone = rotulo("⇪", "icone")
        icone.setAlignment(Qt.AlignCenter)
        layout.addWidget(icone, alignment=Qt.AlignCenter)
        titulo = rotulo("Arraste os documentos aqui", "zonaTitulo")
        layout.addWidget(titulo, alignment=Qt.AlignCenter)
        layout.addWidget(
            rotulo("PDF, JPG, PNG ou uma pasta inteira — de uma empresa por vez", "subtitulo"),
            alignment=Qt.AlignCenter,
        )
        botoes = QHBoxLayout()
        botoes.setAlignment(Qt.AlignCenter)
        botoes.addWidget(botao("Selecionar arquivos", acao=self.escolher_arquivos))
        botoes.addWidget(botao("Selecionar pasta", "secundario", self.escolher_pasta))
        layout.addLayout(botoes)

        self.progresso = QProgressBar()
        self.progresso.setFixedWidth(420)
        self.progresso.hide()
        layout.addWidget(self.progresso, alignment=Qt.AlignCenter)
        self.estado = rotulo("", "subtitulo")
        layout.addWidget(self.estado, alignment=Qt.AlignCenter)

    def _destacar(self, ativa):
        self.setProperty("ativa", "true" if ativa else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def dragEnterEvent(self, evento):
        if evento.mimeData().hasUrls():
            evento.acceptProposedAction()
            self._destacar(True)

    def dragLeaveEvent(self, evento):
        self._destacar(False)

    def dropEvent(self, evento):
        self._destacar(False)
        caminhos = [u.toLocalFile() for u in evento.mimeData().urls() if u.isLocalFile()]
        if caminhos:
            self.arquivos_soltos.emit(caminhos)

    def escolher_arquivos(self):
        caminhos, _ = QFileDialog.getOpenFileNames(
            self, "Selecionar documentos", "",
            "Documentos (*.pdf *.png *.jpg *.jpeg *.tif *.tiff *.bmp *.webp *.txt)",
        )
        if caminhos:
            self.arquivos_soltos.emit(caminhos)

    def escolher_pasta(self):
        pasta = QFileDialog.getExistingDirectory(self, "Selecionar pasta com os documentos")
        if pasta:
            self.arquivos_soltos.emit([pasta])

    def ocupado(self, sim, texto=""):
        self.setAcceptDrops(not sim)
        for b in self.findChildren(QPushButton):
            b.setEnabled(not sim)
        self.progresso.setVisible(sim)
        self.estado.setText(texto)


class PaginaInicio(QWidget):
    def __init__(self, ao_receber):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 26, 30, 26)
        layout.setSpacing(6)
        layout.addWidget(rotulo("Nova conferência", "titulo"))
        layout.addWidget(rotulo(
            "Arraste todos os documentos da empresa e dos beneficiários. "
            "O sistema lê, separa e mostra os dados para você conferir.", "subtitulo", True))
        layout.addSpacing(14)
        self.zona = ZonaArrastar()
        self.zona.arquivos_soltos.connect(ao_receber)
        layout.addWidget(self.zona, 3)
        layout.addSpacing(16)
        layout.addWidget(rotulo("Conferências recentes", "zonaTitulo"))
        self.recentes = tabela(["Empresa", "CNPJ", "Vidas", "Vigência", "Data", "Situação"])
        configurar_tabela_historico(self.recentes)
        self.recentes.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.recentes.cellDoubleClicked.connect(self._abrir)
        layout.addWidget(self.recentes, 2)
        self.atualizar()

    def atualizar(self):
        self._historico = preferencias.ler_historico()[:8]
        preencher_historico(self.recentes, self._historico)

    def _abrir(self, linha, _coluna):
        pasta = self._historico[linha].get("pasta")
        if pasta and Path(pasta).exists():
            abrir_no_sistema(pasta)


def configurar_tabela_historico(t):
    cab = t.horizontalHeader()
    cab.setSectionResizeMode(0, QHeaderView.Stretch)
    for coluna, largura in enumerate([0, 170, 70, 100, 140, 170]):
        if largura:
            t.setColumnWidth(coluna, largura)


def preencher_historico(t, historico):
    t.setRowCount(0)
    for registro in historico:
        linha = t.rowCount()
        t.insertRow(linha)
        valores = [
            registro.get("empresa") or "—", registro.get("cnpj") or "—",
            str(registro.get("vidas", "")), registro.get("vigencia", ""),
            registro.get("data", ""),
        ]
        for coluna, valor in enumerate(valores):
            t.setItem(linha, coluna, item_tabela(valor))
        situacao = registro.get("situacao", "")
        cor = "#4fd394" if situacao == "Pasta gerada" else "#ffb547"
        t.setItem(linha, 5, item_tabela(situacao, cor=cor))


# ===================================================================
# Tela 2: Conferência
# ===================================================================

class PaginaConferencia(QWidget):
    cancelada = Signal()
    gerada = Signal()

    def __init__(self, janela):
        super().__init__()
        self.janela = janela
        self.conf = None
        self._carregando = False
        self.listas = carregar_listas_sindicatos()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 22, 30, 20)
        layout.setSpacing(6)
        self.titulo = rotulo("Conferência", "titulo")
        layout.addWidget(self.titulo)
        layout.addWidget(rotulo(
            "Confira os dados. Corrija qualquer campo, o papel de cada pessoa ou o tipo de "
            "um arquivo antes de confirmar. Dê dois cliques num arquivo para abri-lo.",
            "subtitulo", True))
        layout.addSpacing(10)

        # ---- Cartões ----
        cartoes = QGridLayout()
        cartoes.setSpacing(12)
        self.campo_empresa = QLineEdit()
        self.campo_empresa.editingFinished.connect(self._mudou_empresa)
        self.card_empresa = Card("Empresa", self.campo_empresa)
        self.campo_cnpj = QLineEdit()
        self.campo_cnpj.editingFinished.connect(self._mudou_empresa)
        self.card_cnpj = Card("CNPJ", self.campo_cnpj)
        self.card_tipo = Card("Tipo")
        self.campo_sindicato = QComboBox()
        self.campo_sindicato.setEditable(True)
        self.campo_sindicato.addItems([""] + sorted(self.listas))
        self.campo_sindicato.currentTextChanged.connect(self._mudou_sindicato)
        self.card_sindicato = Card("Sindicato (sugestão)", self.campo_sindicato)
        self.campo_entrada = QDateEdit()
        self.campo_entrada.setCalendarPopup(True)
        self.campo_entrada.setDisplayFormat("dd/MM/yyyy")
        self.campo_entrada.dateChanged.connect(self._mudou_data)
        self.card_vigencia = Card("Entrada no sistema", self.campo_entrada)
        self.card_vidas = Card("Vidas")
        for coluna, card in enumerate([
            self.card_empresa, self.card_cnpj, self.card_tipo,
            self.card_sindicato, self.card_vigencia, self.card_vidas,
        ]):
            cartoes.addWidget(card, 0, coluna)
        for coluna, peso in enumerate([6, 4, 2, 3, 3, 2]):
            cartoes.setColumnStretch(coluna, peso)
        self.campo_cnpj.setMinimumWidth(175)
        self.campo_empresa.setMinimumWidth(240)
        layout.addLayout(cartoes)
        layout.addSpacing(10)

        # ---- Árvore + abas ----
        divisor = QSplitter(Qt.Horizontal)
        painel_arvore = QFrame()
        painel_arvore.setObjectName("painel")
        la = QVBoxLayout(painel_arvore)
        la.setContentsMargins(10, 10, 10, 10)
        la.addWidget(rotulo("PASTA QUE SERÁ GERADA", "cardRotulo"))
        self.arvore = QTreeWidget()
        self.arvore.setHeaderHidden(True)
        self.arvore.itemDoubleClicked.connect(self._abrir_item_arvore)
        la.addWidget(self.arvore)
        divisor.addWidget(painel_arvore)

        painel = QFrame()
        painel.setObjectName("painel")
        lp = QVBoxLayout(painel)
        lp.setContentsMargins(10, 6, 10, 10)
        self.abas = QTabWidget()

        aba_vidas = QWidget()
        lv = QVBoxLayout(aba_vidas)
        lv.setContentsMargins(0, 8, 0, 0)
        self.tabela_vidas = tabela(["Nome", "Papel", "Titular", "Nascimento", "Observação"])
        cab = self.tabela_vidas.horizontalHeader()
        cab.setSectionResizeMode(0, QHeaderView.Interactive)
        cab.setSectionResizeMode(4, QHeaderView.Stretch)
        self.tabela_vidas.setColumnWidth(0, 190)
        self.tabela_vidas.setColumnWidth(1, 160)
        self.tabela_vidas.setColumnWidth(2, 170)
        self.tabela_vidas.setColumnWidth(3, 100)
        self.tabela_vidas.setWordWrap(True)
        self.tabela_vidas.itemChanged.connect(self._mudou_nome)
        lv.addWidget(self.tabela_vidas)
        barra = QHBoxLayout()
        barra.addWidget(botao("+ Adicionar pessoa", "secundario", self._adicionar_pessoa))
        barra.addWidget(botao("Remover pessoa", "secundario", self._remover_pessoa))
        barra.addWidget(botao("Reaplicar regras automáticas", "secundario", self._reaplicar))
        barra.addStretch()
        lv.addLayout(barra)
        self.abas.addTab(aba_vidas, "Vidas")

        self.tabela_arquivos = tabela(["Arquivo", "Identificado como", "Pessoa", "Leitura"])
        cab = self.tabela_arquivos.horizontalHeader()
        cab.setSectionResizeMode(0, QHeaderView.Stretch)
        self.tabela_arquivos.setColumnWidth(1, 190)
        self.tabela_arquivos.setColumnWidth(2, 210)
        self.tabela_arquivos.setColumnWidth(3, 170)
        self.tabela_arquivos.cellDoubleClicked.connect(self._abrir_arquivo)
        self.abas.addTab(self.tabela_arquivos, "Arquivos")
        lp.addWidget(self.abas)

        self.aviso = rotulo("", "alerta", True)
        lp.addWidget(self.aviso)
        rodape = QHBoxLayout()
        rodape.addStretch()
        rodape.addWidget(botao("Cancelar", "secundario", self.cancelada.emit))
        self.botao_confirmar = botao("✔  Confirmar e gerar pasta", "confirmar", self._confirmar)
        rodape.addWidget(self.botao_confirmar)
        lp.addLayout(rodape)
        divisor.addWidget(painel)
        divisor.setSizes([300, 940])
        layout.addWidget(divisor, 1)

    # ---------------- carregar ----------------

    def carregar(self, conferencia):
        self.conf = conferencia
        self._carregando = True
        self.titulo.setText(f"Conferência — {len(conferencia.documentos)} documento(s) lido(s)")
        self.campo_empresa.setText(conferencia.empresa_nome)
        self.campo_cnpj.setText(conferencia.cnpj)
        self.campo_empresa.setCursorPosition(0)
        self.campo_cnpj.setCursorPosition(0)
        self.campo_sindicato.setCurrentText(conferencia.sindicato)
        self.card_sindicato.definir_nota(conferencia.mensagem_sindicato, alerta=True)
        d = conferencia.data_entrada
        self.campo_entrada.setDate(QDate(d.year, d.month, d.day))
        self._carregando = False
        self.atualizar_tudo()
        self.abas.setCurrentIndex(0)

    def atualizar_tudo(self):
        self._preencher_vidas()
        self._preencher_arquivos()
        self.atualizar_resumo()

    def atualizar_resumo(self):
        c = self.conf
        tipo = c.tipo_empresa
        valores_tipo = {
            emp.MEI: ("MEI", "CCMEI"),
            emp.NORMAL: ("NORMAL", "Contrato Social"),
            emp.CONFLITO: ("CONFLITO", "CCMEI e Contrato Social"),
            emp.NAO_IDENTIFICADO: ("—", "Falta CCMEI ou Contrato Social"),
        }
        valor, nota = valores_tipo[tipo]
        self.card_tipo.valor.setText(valor)
        self.card_tipo.definir_nota(nota, alerta=tipo in (emp.CONFLITO, emp.NAO_IDENTIFICADO))
        self.card_vigencia.definir_nota(f"Vigência: {c.vigencia_texto}")
        titulares = len(c.titulares())
        self.card_vidas.valor.setText(str(c.vidas))
        self.card_vidas.definir_nota(f"{titulares} titular(es) · {c.vidas - titulares} dependente(s)")
        cnpj_ok = emp.cnpj_valido("".join(ch for ch in c.cnpj if ch.isdigit()))
        self.card_cnpj.definir_nota("" if cnpj_ok else "CNPJ inválido ou ausente", alerta=not cnpj_ok)

        pendencias = c.pendencias()
        if pendencias:
            self.aviso.setObjectName("alerta")
            self.aviso.setText("⚠  Pendências:\n• " + "\n• ".join(pendencias))
        else:
            self.aviso.setObjectName("ok")
            self.aviso.setText("✔  Nenhuma pendência. Confira os dados e confirme.")
        self.aviso.style().unpolish(self.aviso)
        self.aviso.style().polish(self.aviso)
        self._preencher_arvore()

    def _preencher_arvore(self):
        self.arvore.clear()
        raiz = QTreeWidgetItem([f"📁 {saida.nome_pasta_raiz(self.conf)}"])
        raiz.setFont(0, QFont(raiz.font(0).family(), -1, QFont.Bold))
        self.arvore.addTopLevelItem(raiz)
        pastas = {}
        for relativo, origem in saida.montar_plano(self.conf):
            pai = raiz
            caminho = Path()
            for parte in relativo.parts[:-1]:
                caminho = caminho / parte
                if caminho not in pastas:
                    item = QTreeWidgetItem([f"📁 {parte}"])
                    if parte == "REVISAR":
                        item.setForeground(0, QColor("#ffb547"))
                    pai.addChild(item)
                    pastas[caminho] = item
                pai = pastas[caminho]
            folha = QTreeWidgetItem([f"📄 {relativo.name}"])
            folha.setForeground(0, QColor("#b9c6e0"))
            folha.setData(0, Qt.UserRole, str(origem) if origem else "")
            if origem:
                folha.setToolTip(0, f"Original: {origem.name}")
            pai.addChild(folha)
        self.arvore.expandAll()

    def _preencher_vidas(self):
        c = self.conf
        self._carregando = True
        t = self.tabela_vidas
        t.setRowCount(0)
        for pessoa in c.pessoas:
            linha = t.rowCount()
            t.insertRow(linha)
            nome = item_tabela(pessoa.nome, editavel=True)
            nome.setData(Qt.UserRole, pessoa.id)
            t.setItem(linha, 0, nome)

            papel = QComboBox()
            for chave, texto in pes.NOMES_PAPEIS.items():
                papel.addItem(texto, chave)
            papel.setCurrentIndex(papel.findData(pessoa.papel))
            papel.currentIndexChanged.connect(
                lambda _i, p=pessoa, w=papel: self._mudou_papel(p, w.currentData()))
            t.setCellWidget(linha, 1, papel)

            titular = QComboBox()
            titular.addItem("—", None)
            for outro in c.titulares():
                if outro.id != pessoa.id:
                    titular.addItem(outro.nome, outro.id)
            indice = titular.findData(pessoa.titular_id)
            titular.setCurrentIndex(indice if indice >= 0 else 0)
            titular.setEnabled(pessoa.papel in pes.DEPENDENTES)
            titular.currentIndexChanged.connect(
                lambda _i, p=pessoa, w=titular: self._mudou_titular(p, w.currentData()))
            t.setCellWidget(linha, 2, titular)

            nascimento = QLineEdit(pessoa.nascimento.strftime("%d/%m/%Y") if pessoa.nascimento else "")
            nascimento.setPlaceholderText("dd/mm/aaaa")
            nascimento.editingFinished.connect(
                lambda p=pessoa, w=nascimento: self._mudou_nascimento(p, w))
            t.setCellWidget(linha, 3, nascimento)

            cor = "#7d8aa6" if pessoa.conta_como_vida else "#ffb547"
            obs = item_tabela(pessoa.motivo, cor=cor)
            obs.setToolTip(pessoa.motivo)
            t.setItem(linha, 4, obs)
        for linha in range(t.rowCount()):
            t.setRowHeight(linha, 48)
        self._carregando = False

    def _preencher_arquivos(self):
        c = self.conf
        t = self.tabela_arquivos
        t.setRowCount(0)
        for d in c.documentos:
            linha = t.rowCount()
            t.insertRow(linha)
            nome = item_tabela(d.nome)
            nome.setToolTip(str(d.caminho))
            t.setItem(linha, 0, nome)

            tipo = QComboBox()
            for chave, texto in doc.NOMES_TIPOS.items():
                tipo.addItem(texto, chave)
            tipo.setCurrentIndex(tipo.findData(d.tipo))
            tipo.currentIndexChanged.connect(
                lambda _i, documento=d, w=tipo: self._mudou_tipo(documento, w.currentData()))
            t.setCellWidget(linha, 1, tipo)

            pessoa = QComboBox()
            pessoa.addItem("— (empresa / nenhuma)", None)
            for p in c.pessoas:
                pessoa.addItem(p.nome, p.id)
            indice = pessoa.findData(d.pessoa_id)
            pessoa.setCurrentIndex(indice if indice >= 0 else 0)
            pessoa.setEnabled(d.tipo not in doc.TIPOS_EMPRESA)
            pessoa.currentIndexChanged.connect(
                lambda _i, documento=d, w=pessoa: self._mudou_pessoa_doc(documento, w.currentData()))
            t.setCellWidget(linha, 2, pessoa)

            ruim = d.tipo == doc.DESCONHECIDO or not d.texto.strip()
            t.setItem(linha, 3, item_tabela(d.origem_leitura, cor="#ffb547" if ruim else "#7d8aa6"))

    # ---------------- edições ----------------

    def _depois(self, funcao):
        """Executa depois do sinal atual (evita apagar o widget que emitiu o sinal)."""
        QTimer.singleShot(0, funcao)

    def _mudou_empresa(self):
        if self._carregando or not self.conf:
            return
        self.conf.empresa_nome = self.campo_empresa.text().strip().upper()
        cnpj = "".join(ch for ch in self.campo_cnpj.text() if ch.isdigit())
        self.conf.cnpj = emp.formatar_cnpj(cnpj) if len(cnpj) == 14 else self.campo_cnpj.text().strip()
        self._carregando = True
        self.campo_empresa.setText(self.conf.empresa_nome)
        self.campo_cnpj.setText(self.conf.cnpj)
        self._carregando = False
        self.atualizar_resumo()

    def _mudou_sindicato(self, texto):
        if self._carregando or not self.conf:
            return
        self.conf.sindicato = texto.strip()
        self.atualizar_resumo()

    def _mudou_data(self, qdata):
        if self._carregando or not self.conf:
            return
        self.conf.data_entrada = date(qdata.year(), qdata.month(), qdata.day())
        self._depois(self.atualizar_tudo)

    def _mudou_nome(self, item):
        if self._carregando or item.column() != 0:
            return
        pessoa = self.conf.pessoa(item.data(Qt.UserRole))
        novo = " ".join(item.text().split()).upper()
        if pessoa and novo:
            pessoa.nome = novo
        self._depois(self.atualizar_tudo)

    def _mudou_papel(self, pessoa, papel):
        if self._carregando:
            return
        pessoa.papel = papel
        if papel in pes.TITULARES:
            pessoa.titular_id = None
            # quem dependia desta pessoa continua ligado; quem deixou de
            # ser titular perde os dependentes
        else:
            for outro in self.conf.pessoas:
                if outro.titular_id == pessoa.id:
                    outro.titular_id = None
        if papel in pes.DEPENDENTES and pessoa.titular_id is None:
            titulares = [p for p in self.conf.titulares() if p.id != pessoa.id]
            if len(titulares) == 1:
                pessoa.titular_id = titulares[0].id
        pessoa.motivo = "Definido manualmente"
        self._depois(self.atualizar_tudo)

    def _mudou_titular(self, pessoa, titular_id):
        if self._carregando:
            return
        pessoa.titular_id = titular_id
        pessoa.motivo = "Definido manualmente"
        self._depois(self.atualizar_tudo)

    def _mudou_nascimento(self, pessoa, campo):
        texto = campo.text().strip()
        if not texto:
            pessoa.nascimento = None
        else:
            try:
                dia, mes, ano = (int(x) for x in texto.replace("-", "/").replace(".", "/").split("/"))
                pessoa.nascimento = date(ano, mes, dia)
            except ValueError:
                QMessageBox.warning(self, "Data inválida", "Use o formato dd/mm/aaaa.")
                return
        self._depois(self.atualizar_tudo)

    def _mudou_tipo(self, documento, tipo):
        documento.tipo = tipo
        if tipo in doc.TIPOS_EMPRESA:
            documento.pessoa_id = None
        self._depois(self.atualizar_tudo)

    def _mudou_pessoa_doc(self, documento, pessoa_id):
        documento.pessoa_id = pessoa_id
        self._depois(self.atualizar_resumo)

    def _adicionar_pessoa(self):
        nome, ok = QInputDialog.getText(self, "Adicionar pessoa", "Nome completo:")
        if ok and nome.strip():
            pessoa = self.conf.nova_pessoa(" ".join(nome.split()).upper())
            pessoa.motivo = "Adicionada manualmente: ligue os documentos na aba Arquivos"
            self.atualizar_tudo()

    def _remover_pessoa(self):
        linha = self.tabela_vidas.currentRow()
        if linha < 0:
            QMessageBox.information(self, "Remover pessoa", "Selecione uma pessoa na tabela.")
            return
        pessoa = self.conf.pessoa(self.tabela_vidas.item(linha, 0).data(Qt.UserRole))
        if QMessageBox.question(
            self, "Remover pessoa",
            f"Remover {pessoa.nome}? Os documentos dela irão para a pasta REVISAR.",
        ) != QMessageBox.Yes:
            return
        self.conf.pessoas.remove(pessoa)
        for d in self.conf.documentos:
            if d.pessoa_id == pessoa.id:
                d.pessoa_id = None
        for outro in self.conf.pessoas:
            if outro.titular_id == pessoa.id:
                outro.titular_id = None
        self.atualizar_tudo()

    def _reaplicar(self):
        if QMessageBox.question(
            self, "Reaplicar regras",
            "As escolhas manuais de papel e titular serão substituídas pelas regras "
            "automáticas. Continuar?",
        ) == QMessageBox.Yes:
            self.conf.reaplicar_regras()
            self.atualizar_tudo()

    def _abrir_arquivo(self, linha, coluna):
        if coluna == 0:
            abrir_no_sistema(self.conf.documentos[linha].caminho)

    def _abrir_item_arvore(self, item, _coluna):
        origem = item.data(0, Qt.UserRole)
        if origem:
            abrir_no_sistema(origem)

    # ---------------- confirmar ----------------

    def _confirmar(self):
        self._mudou_empresa()
        pendencias = self.conf.pendencias()
        if pendencias:
            resposta = QMessageBox.question(
                self, "Há pendências",
                "Ainda há pendências:\n\n• " + "\n• ".join(pendencias)
                + "\n\nGerar a pasta mesmo assim? O que não foi resolvido vai para REVISAR.",
            )
            if resposta != QMessageBox.Yes:
                return

        config = preferencias.ler_config()
        destino = QFileDialog.getExistingDirectory(
            self, "Onde salvar a pasta da empresa?", config.get("pasta_saida", ""))
        if not destino:
            return
        try:
            pasta, arquivo_zip = saida.gerar_pasta(self.conf, destino, config.get("gerar_zip", True))
        except Exception as erro:
            QMessageBox.critical(self, "Erro ao gerar a pasta", str(erro))
            return

        situacao = "Pasta gerada" if not pendencias else "Gerada com pendências"
        preferencias.registrar_historico(self.conf, situacao, pasta)
        config["pasta_saida"] = destino
        preferencias.gravar_config(config)

        mensagem = QMessageBox(self)
        mensagem.setWindowTitle("Pasta gerada")
        texto = f"Pasta criada em:\n{pasta}"
        if arquivo_zip:
            texto += f"\n\nArquivo compactado:\n{arquivo_zip}"
        mensagem.setText(texto)
        abrir = mensagem.addButton("Abrir pasta", QMessageBox.AcceptRole)
        mensagem.addButton("Fechar", QMessageBox.RejectRole)
        mensagem.exec()
        if mensagem.clickedButton() is abrir:
            abrir_no_sistema(pasta)
        self.gerada.emit()


# ===================================================================
# Outras telas
# ===================================================================

class PaginaHistorico(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 26, 30, 26)
        layout.addWidget(rotulo("Histórico", "titulo"))
        layout.addWidget(rotulo(
            "Conferências feitas neste computador. Dois cliques abrem a pasta gerada.", "subtitulo"))
        layout.addSpacing(10)
        self.tabela = tabela(["Empresa", "CNPJ", "Vidas", "Vigência", "Data", "Situação"])
        configurar_tabela_historico(self.tabela)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela.cellDoubleClicked.connect(self._abrir)
        layout.addWidget(self.tabela)

    def atualizar(self):
        self._historico = preferencias.ler_historico()
        preencher_historico(self.tabela, self._historico)

    def _abrir(self, linha, _coluna):
        pasta = self._historico[linha].get("pasta")
        if pasta and Path(pasta).exists():
            abrir_no_sistema(pasta)


class PaginaSindicatos(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 26, 30, 26)
        layout.addWidget(rotulo("Sindicatos / CNAEs", "titulo"))
        layout.addWidget(rotulo(
            "O sindicato é sugerido somente pelo CNAE principal do cartão CNPJ. As listas "
            "ficam em arquivos .md na pasta abaixo; para incluir um sindicato, adicione um "
            "arquivo no mesmo formato e reabra o programa.", "subtitulo", True))
        layout.addSpacing(10)
        self.tabela = tabela(["Sindicato", "CNAEs na lista"])
        self.tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.tabela)
        linha = QHBoxLayout()
        linha.addWidget(rotulo(f"Pasta: {PASTA_CNAES_PADRAO}", "subtitulo"))
        linha.addStretch()
        linha.addWidget(botao("Abrir pasta das listas", "secundario",
                              lambda: abrir_no_sistema(PASTA_CNAES_PADRAO)))
        layout.addLayout(linha)
        for nome, cnaes in sorted(carregar_listas_sindicatos().items()):
            n = self.tabela.rowCount()
            self.tabela.insertRow(n)
            self.tabela.setItem(n, 0, item_tabela(nome))
            self.tabela.setItem(n, 1, item_tabela(str(len(cnaes))))


class PaginaConfiguracoes(QWidget):
    def __init__(self):
        super().__init__()
        self.config = preferencias.ler_config()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 26, 30, 26)
        layout.setSpacing(8)
        layout.addWidget(rotulo("Configurações", "titulo"))
        layout.addSpacing(10)

        layout.addWidget(rotulo("PASTA PADRÃO PARA SALVAR", "cardRotulo"))
        linha = QHBoxLayout()
        self.pasta = QLineEdit(self.config["pasta_saida"])
        linha.addWidget(self.pasta)
        linha.addWidget(botao("Procurar", "secundario", self._escolher_pasta))
        layout.addLayout(linha)
        self.zip = QCheckBox("Gerar também um arquivo .zip da pasta")
        self.zip.setChecked(bool(self.config.get("gerar_zip", True)))
        layout.addWidget(self.zip)
        layout.addSpacing(16)

        layout.addWidget(rotulo("LEITURA DE IMAGENS E PDF ESCANEADO (OCR)", "cardRotulo"))
        linha = QHBoxLayout()
        self.tesseract = QLineEdit(self.config.get("tesseract", ""))
        self.tesseract.setPlaceholderText(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
        linha.addWidget(self.tesseract)
        linha.addWidget(botao("Procurar", "secundario", self._escolher_tesseract))
        layout.addLayout(linha)
        self.estado_ocr = rotulo("", "subtitulo", True)
        layout.addWidget(self.estado_ocr)
        layout.addSpacing(16)
        linha = QHBoxLayout()
        linha.addWidget(botao("Salvar", acao=self._salvar))
        linha.addStretch()
        layout.addLayout(linha)
        layout.addStretch()
        self._mostrar_ocr()

    def _mostrar_ocr(self):
        if ocr_disponivel():
            self.estado_ocr.setText("✔ OCR disponível: fotos e PDFs escaneados serão lidos.")
        else:
            self.estado_ocr.setText(
                "⚠ OCR não encontrado. Instale o Tesseract OCR com o idioma Português e "
                "informe o caminho do tesseract.exe. Sem OCR, fotos e PDFs escaneados são "
                "identificados só pelo nome do arquivo.")

    def _escolher_pasta(self):
        pasta = QFileDialog.getExistingDirectory(self, "Pasta padrão", self.pasta.text())
        if pasta:
            self.pasta.setText(pasta)

    def _escolher_tesseract(self):
        arquivo, _ = QFileDialog.getOpenFileName(self, "Localizar tesseract", "", "Programa (*.exe);;Todos (*)")
        if arquivo:
            self.tesseract.setText(arquivo)

    def _salvar(self):
        self.config.update({
            "pasta_saida": self.pasta.text().strip(),
            "gerar_zip": self.zip.isChecked(),
            "tesseract": self.tesseract.text().strip(),
        })
        preferencias.gravar_config(self.config)
        configurar_tesseract(self.config["tesseract"])
        self._mostrar_ocr()
        QMessageBox.information(self, "Configurações", "Configurações salvas.")


# ===================================================================
# Janela principal
# ===================================================================

class JanelaPrincipal(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GBMA Seguros — Conferência de Documentos")
        self.resize(1360, 840)
        self.setMinimumSize(1100, 700)
        self._thread = None
        self._em_conferencia = False

        raiz = QWidget()
        raiz.setObjectName("raiz")
        self.setCentralWidget(raiz)
        layout = QHBoxLayout(raiz)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        lateral = QFrame()
        lateral.setObjectName("lateral")
        lateral.setFixedWidth(215)
        ll = QVBoxLayout(lateral)
        ll.setContentsMargins(14, 22, 14, 16)
        ll.setSpacing(6)
        logo = rotulo(f'GBMA <span style="color:{AZUL}">Seguros</span>', "logo")
        logo.setTextFormat(Qt.RichText)
        ll.addWidget(logo)

        self.paginas = QStackedWidget()
        self.inicio = PaginaInicio(self.iniciar_analise)
        self.conferencia = PaginaConferencia(self)
        self.historico = PaginaHistorico()
        self.sindicatos = PaginaSindicatos()
        self.configuracoes = PaginaConfiguracoes()
        for pagina in (self.inicio, self.conferencia, self.historico,
                       self.sindicatos, self.configuracoes):
            self.paginas.addWidget(pagina)
        self.conferencia.cancelada.connect(self._cancelar_conferencia)
        self.conferencia.gerada.connect(self._fim_conferencia)

        self.botoes_nav = []
        for texto, pagina in [
            ("▣  Nova conferência", self.inicio),
            ("☰  Histórico", self.historico),
            ("⚙  Sindicatos / CNAEs", self.sindicatos),
            ("⚙  Configurações", self.configuracoes),
        ]:
            b = QPushButton(texto)
            b.setObjectName("nav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _c, p=pagina, bt=b: self.ir_para(p, bt))
            ll.addWidget(b)
            self.botoes_nav.append(b)
        ll.addStretch()
        ll.addWidget(rotulo(f"versão {__version__}", "versao"))
        self.botoes_nav[0].setChecked(True)

        layout.addWidget(lateral)
        layout.addWidget(self.paginas, 1)

    def ir_para(self, pagina, botao_nav=None):
        if pagina is self.inicio and self._em_conferencia:
            # "Nova conferência" com uma conferência aberta: volta para ela
            pagina = self.conferencia
        for b in self.botoes_nav:
            b.setChecked(b is botao_nav)
        if pagina is self.historico:
            self.historico.atualizar()
        if pagina is self.inicio:
            self.inicio.atualizar()
        self.paginas.setCurrentWidget(pagina)

    def iniciar_analise(self, caminhos):
        arquivos = listar_arquivos(caminhos)
        if not arquivos:
            QMessageBox.warning(self, "Nenhum documento",
                                "Nenhum arquivo PDF, imagem ou TXT foi encontrado.")
            return
        self.inicio.zona.ocupado(True, f"Lendo {len(arquivos)} arquivo(s)…")
        self.inicio.zona.progresso.setMaximum(len(arquivos))
        self.inicio.zona.progresso.setValue(0)

        self._thread = QThread()
        self._trabalhador = Trabalhador(caminhos)
        self._trabalhador.moveToThread(self._thread)
        self._thread.started.connect(self._trabalhador.executar)
        self._trabalhador.progresso.connect(self._progresso)
        self._trabalhador.concluido.connect(self._analise_concluida)
        self._trabalhador.falhou.connect(self._analise_falhou)
        self._trabalhador.concluido.connect(self._thread.quit)
        self._trabalhador.falhou.connect(self._thread.quit)
        self._thread.start()

    def _progresso(self, indice, total, nome):
        self.inicio.zona.progresso.setValue(indice)
        self.inicio.zona.estado.setText(f"Lendo {indice} de {total}: {nome}")

    def _analise_concluida(self, conferencia):
        self.inicio.zona.ocupado(False)
        self._em_conferencia = True
        self.conferencia.carregar(conferencia)
        self.paginas.setCurrentWidget(self.conferencia)

    def _analise_falhou(self, erro):
        self.inicio.zona.ocupado(False)
        QMessageBox.critical(self, "Erro na leitura", erro)

    def _cancelar_conferencia(self):
        if QMessageBox.question(
            self, "Cancelar", "Descartar esta conferência? Os arquivos originais não são alterados."
        ) == QMessageBox.Yes:
            self._fim_conferencia()

    def _fim_conferencia(self):
        self._em_conferencia = False
        self.paginas.setCurrentWidget(self.inicio)
        self.inicio.atualizar()
        self.ir_para(self.inicio, self.botoes_nav[0])


def main():
    configurar_tesseract(preferencias.ler_config().get("tesseract"))
    app = QApplication(sys.argv)
    app.setApplicationName("GBMA Seguros")
    app.setStyleSheet(ESTILO)
    janela = JanelaPrincipal()
    janela.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
