"""
Uma conferência: os documentos de UMA empresa, lidos e organizados.

Fluxo:
1. analisar(arquivos) lê e classifica tudo e aplica as regras.
2. O usuário confere e corrige na tela (ou no relatório).
3. saida.gerar_pasta() cria a pasta final para download.
"""

from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Callable, List, Optional

from . import documentos as doc
from . import empresa as emp
from . import pessoas as pes
from .sindicatos import (
    carregar_listas_sindicatos, ler_cnae_principal, sugerir_sindicato,
)
from .textos import EXTENSOES_ACEITAS, extrair_texto


@dataclass
class Documento:
    caminho: Path
    tipo: str = doc.DESCONHECIDO
    origem_tipo: str = ""
    texto: str = ""
    origem_leitura: str = ""
    pessoa_id: Optional[int] = None

    @property
    def nome(self):
        return self.caminho.name

    @property
    def nome_tipo(self):
        return doc.NOMES_TIPOS.get(self.tipo, self.tipo)


@dataclass
class Conferencia:
    documentos: List[Documento] = field(default_factory=list)
    pessoas: List[pes.Pessoa] = field(default_factory=list)
    data_entrada: date = field(default_factory=date.today)
    empresa_nome: str = ""
    cnpj: str = ""
    cnae: Optional[str] = None
    sindicato: str = ""
    mensagem_sindicato: str = ""

    # ---------------- dados calculados ----------------

    def documentos_do_tipo(self, *tipos):
        return [d for d in self.documentos if d.tipo in tipos]

    @property
    def tipo_empresa(self):
        return emp.identificar_tipo_empresa(
            bool(self.documentos_do_tipo(doc.CCMEI)),
            bool(self.documentos_do_tipo(doc.CONTRATO_SOCIAL)),
        )

    @property
    def vigencia(self):
        return emp.calcular_vigencia(self.data_entrada)

    @property
    def vigencia_texto(self):
        return emp.formatar_vigencia(self.vigencia)

    @property
    def vidas(self):
        return sum(1 for p in self.pessoas if p.conta_como_vida)

    def pessoa(self, pessoa_id):
        return next((p for p in self.pessoas if p.id == pessoa_id), None)

    def titulares(self):
        return [p for p in self.pessoas if p.papel in pes.TITULARES]

    def nova_pessoa(self, nome):
        proximo = max((p.id for p in self.pessoas), default=0) + 1
        pessoa = pes.Pessoa(id=proximo, nome=nome)
        self.pessoas.append(pessoa)
        return pessoa

    def pendencias(self):
        """Lista de textos com tudo o que precisa de atenção antes de gerar."""
        itens = []
        if not self.documentos_do_tipo(doc.CNPJ):
            itens.append("Cartão CNPJ não encontrado")
        if not emp.cnpj_valido("".join(c for c in self.cnpj if c.isdigit())):
            itens.append("CNPJ não informado ou inválido")
        if not self.empresa_nome.strip():
            itens.append("Nome da empresa não informado")

        tipo = self.tipo_empresa
        if tipo == emp.NAO_IDENTIFICADO:
            itens.append("Falta CCMEI ou Contrato Social")
        elif tipo == emp.CONFLITO:
            itens.append("CCMEI e Contrato Social juntos: confira o tipo da empresa")

        donos = [p for p in self.pessoas if p.papel == pes.TITULAR_DONO]
        if not donos:
            itens.append("Nenhum titular dono identificado (documento do proprietário)")
        for dono in donos:
            tem_identidade = any(
                d.pessoa_id == dono.id and d.tipo in doc.TIPOS_IDENTIDADE
                for d in self.documentos
            )
            if not tem_identidade:
                itens.append(f"Falta RG ou CNH do proprietário {dono.nome}")

        if any(p.papel == pes.TITULAR_FUNCIONARIO for p in self.pessoas):
            if not self.documentos_do_tipo(doc.ESOCIAL):
                itens.append("Há titular funcionário: falta o eSocial")
            if not self.documentos_do_tipo(doc.FGTS):
                itens.append("Há titular funcionário: falta o FGTS")

        for pessoa in self.pessoas:
            if pessoa.papel == pes.A_DEFINIR:
                itens.append(f"{pessoa.nome}: a definir ({pessoa.motivo})")
            else:
                itens.extend(pes.validar_escolha_manual(pessoa, self.pessoas, self.data_entrada))

        nao_identificados = self.documentos_do_tipo(doc.DESCONHECIDO)
        if nao_identificados:
            itens.append(f"{len(nao_identificados)} arquivo(s) não identificado(s)")

        sem_dono = [
            d for d in self.documentos
            if d.tipo in doc.TIPOS_PESSOAIS and d.pessoa_id is None
        ]
        if sem_dono:
            itens.append(f"{len(sem_dono)} documento(s) pessoal(is) sem pessoa ligada")

        if not self.sindicato.strip():
            itens.append("Sindicato não definido")
        return itens

    # ---------------- regras ----------------

    def reaplicar_regras(self):
        """Reaplica as regras automáticas a todas as pessoas."""
        for d in self.documentos_do_tipo(*doc.TIPOS_VINCULO_CONJUGE):
            d.pessoa_id = None
        pes.aplicar_regras(self.pessoas, self.documentos, self.data_entrada)


def listar_arquivos(caminhos):
    """Expande pastas e devolve só os arquivos com extensão aceita."""
    arquivos = []
    for caminho in caminhos:
        caminho = Path(caminho)
        if caminho.is_dir():
            arquivos.extend(
                p for p in sorted(caminho.rglob("*"))
                if p.is_file() and p.suffix.lower() in EXTENSOES_ACEITAS
            )
        elif caminho.is_file() and caminho.suffix.lower() in EXTENSOES_ACEITAS:
            arquivos.append(caminho)
    vistos, unicos = set(), []
    for arquivo in arquivos:
        chave = arquivo.resolve()
        if chave not in vistos:
            vistos.add(chave)
            unicos.append(arquivo)
    return unicos


def analisar(caminhos, data_entrada=None, listas_sindicatos=None,
             progresso: Optional[Callable[[int, int, str], None]] = None):
    """Lê todos os arquivos e monta a conferência com as sugestões."""
    arquivos = listar_arquivos(caminhos)
    conferencia = Conferencia(data_entrada=data_entrada or date.today())

    # 1. Leitura e tipo de cada arquivo
    for indice, arquivo in enumerate(arquivos, start=1):
        if progresso:
            progresso(indice, len(arquivos), arquivo.name)
        texto, origem_leitura = extrair_texto(arquivo)
        tipo, origem_tipo = doc.classificar_documento(arquivo.name, texto)
        conferencia.documentos.append(Documento(
            caminho=arquivo, tipo=tipo, origem_tipo=origem_tipo,
            texto=texto, origem_leitura=origem_leitura,
        ))

    # 2. Dados da empresa
    fontes = (
        conferencia.documentos_do_tipo(doc.CNPJ)
        + conferencia.documentos_do_tipo(doc.CCMEI)
        + conferencia.documentos_do_tipo(doc.CONTRATO_SOCIAL)
    )
    for d in fontes:
        if not conferencia.cnpj:
            cnpj = emp.encontrar_cnpj(d.texto)
            if cnpj:
                conferencia.cnpj = emp.formatar_cnpj(cnpj)
        if not conferencia.empresa_nome:
            conferencia.empresa_nome = emp.encontrar_nome_empresarial(d.texto) or ""

    # 3. Sindicato pelo CNAE principal do cartão CNPJ
    if listas_sindicatos is None:
        listas_sindicatos = carregar_listas_sindicatos()
    cnaes = {
        c for c in (ler_cnae_principal(d.texto) for d in conferencia.documentos_do_tipo(doc.CNPJ))
        if c
    }
    if len(cnaes) > 1:
        conferencia.mensagem_sindicato = "Cartões CNPJ com CNAEs diferentes: revisão manual"
    else:
        conferencia.cnae = cnaes.pop() if cnaes else None
        sindicato, mensagem = sugerir_sindicato(conferencia.cnae, listas_sindicatos)
        conferencia.sindicato = sindicato or ""
        conferencia.mensagem_sindicato = mensagem
    if not conferencia.documentos_do_tipo(doc.CNPJ):
        conferencia.mensagem_sindicato = "Cartão CNPJ não encontrado: escolha o sindicato"

    # 4. Pessoas (um beneficiário por nome encontrado nos documentos pessoais)
    for d in conferencia.documentos:
        if d.tipo not in doc.TIPOS_PESSOAIS:
            continue
        nome = pes.ler_nome(d.texto) or pes.nome_pelo_arquivo(d.nome)
        if not nome:
            continue
        pessoa = next(
            (p for p in conferencia.pessoas if pes.nomes_iguais(p.nome, nome)), None
        )
        if pessoa is None:
            pessoa = conferencia.nova_pessoa(nome)
        d.pessoa_id = pessoa.id
        if pessoa.nascimento is None:
            pessoa.nascimento = pes.ler_nascimento(d.texto)

    conferencia.reaplicar_regras()
    return conferencia
