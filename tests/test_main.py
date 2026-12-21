"""Testes do sistema GBMA com documentos FICTÍCIOS em TXT."""

import contextlib
import io
import tempfile
import unittest
from datetime import date
from pathlib import Path

from gbma import documentos as doc
from gbma import empresa as emp
from gbma import pessoas as pes
from gbma import saida
from gbma.conferencia import analisar
from gbma.sindicatos import ler_cnae_principal, sugerir_sindicato
from gbma.textos import extrair_texto

CNPJ_FICTICIO = "12.345.678/0001-95"
LISTAS = {"SINTRAH-PE": {"5611201"}, "SINTTEL-PE": {"6110801"}}
ENTRADA = date(2026, 12, 10)

CARTAO = f"""COMPROVANTE DE INSCRICAO E DE SITUACAO CADASTRAL
NUMERO DE INSCRICAO
{CNPJ_FICTICIO}
NOME EMPRESARIAL
PADARIA FICTICIA LTDA
TITULO DO ESTABELECIMENTO (NOME DE FANTASIA)
CODIGO E DESCRICAO DA ATIVIDADE ECONOMICA PRINCIPAL
56.11-2-01 - Restaurantes
CODIGO E DESCRICAO DAS ATIVIDADES ECONOMICAS SECUNDARIAS
61.10-8-01
"""


def identidade(nome, nascimento, filiacao=()):
    linhas = ["CARTEIRA DE IDENTIDADE", "NOME", nome, "FILIACAO", *filiacao,
              "DATA DE NASCIMENTO", nascimento]
    return "\n".join(linhas)


class Pasta:
    """Cria arquivos TXT fictícios numa pasta temporária."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.caminho = Path(self._tmp.name)

    def add(self, nome, texto):
        (self.caminho / nome).write_text(texto, encoding="utf-8")
        return self

    def analisar(self, data=ENTRADA):
        return analisar([self.caminho], data_entrada=data, listas_sindicatos=LISTAS)

    def fechar(self):
        self._tmp.cleanup()


def papeis(conferencia):
    return {p.nome: p.papel for p in conferencia.pessoas}


class Vigencia(unittest.TestCase):
    def test_ate_dia_15_fica_no_mesmo_mes(self):
        self.assertEqual(emp.calcular_vigencia(date(2026, 3, 15)), date(2026, 3, 1))
        self.assertEqual(emp.calcular_vigencia(date(2026, 3, 1)), date(2026, 3, 1))

    def test_depois_do_dia_15_vai_para_o_proximo_mes(self):
        self.assertEqual(emp.calcular_vigencia(date(2026, 3, 16)), date(2026, 4, 1))

    def test_dezembro_vira_o_ano(self):
        self.assertEqual(emp.calcular_vigencia(date(2026, 12, 21)), date(2027, 1, 1))
        self.assertEqual(emp.formatar_vigencia(date(2027, 1, 1)), "01/01/2027")


class Empresa(unittest.TestCase):
    def test_cnpj_valido_e_invalido(self):
        self.assertTrue(emp.cnpj_valido("12345678000195"))
        self.assertFalse(emp.cnpj_valido("12345678000100"))
        self.assertFalse(emp.cnpj_valido("11111111111111"))

    def test_le_cnpj_e_nome_do_cartao(self):
        self.assertEqual(emp.encontrar_cnpj(CARTAO), "12345678000195")
        self.assertEqual(emp.encontrar_nome_empresarial(CARTAO), "PADARIA FICTICIA LTDA")

    def test_cnae_principal_ignora_secundarias(self):
        self.assertEqual(ler_cnae_principal(CARTAO), "5611201")
        self.assertEqual(sugerir_sindicato("5611201", LISTAS)[0], "SINTRAH-PE")
        self.assertIsNone(sugerir_sindicato("9999999", LISTAS)[0])

    def test_tipo_da_empresa(self):
        self.assertEqual(emp.identificar_tipo_empresa(True, False), emp.MEI)
        self.assertEqual(emp.identificar_tipo_empresa(False, True), emp.NORMAL)
        self.assertEqual(emp.identificar_tipo_empresa(True, True), emp.CONFLITO)
        self.assertEqual(emp.identificar_tipo_empresa(False, False), emp.NAO_IDENTIFICADO)


class Classificacao(unittest.TestCase):
    def test_conteudo_tem_prioridade(self):
        self.assertEqual(doc.classificar_documento("x.pdf", "CONTRATO SOCIAL ... carteira de identidade")[0],
                         doc.CONTRATO_SOCIAL)
        self.assertEqual(doc.classificar_documento("x.pdf", "Certificado da Condição de Microempreendedor "
                                                            "Individual CNPJ")[0], doc.CCMEI)
        self.assertEqual(doc.classificar_documento("x.pdf", "CERTIDAO DE CASAMENTO data de nascimento")[0],
                         doc.CERTIDAO_CASAMENTO)

    def test_nome_do_arquivo_quando_nao_ha_texto(self):
        self.assertEqual(doc.classificar_documento("Cóntrato_Social-teste.jpg", ""),
                         (doc.CONTRATO_SOCIAL, "Nome do arquivo"))
        self.assertEqual(doc.classificar_documento("RG MARIA.jpg", "")[0], doc.RG)
        self.assertEqual(doc.classificar_documento("foto.jpg", "")[0], doc.DESCONHECIDO)

    def test_txt_tenta_cp1252_apos_falha_utf8(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "documento.txt"
            arquivo.write_bytes("Identificação".encode("cp1252"))
            self.assertEqual(extrair_texto(arquivo)[0], "Identificação")


class LeituraDePessoas(unittest.TestCase):
    def test_nome_e_nascimento(self):
        texto = identidade("MARIA DA SILVA", "05/06/1980")
        self.assertEqual(pes.ler_nome(texto), "MARIA DA SILVA")
        self.assertEqual(pes.ler_nascimento(texto), date(1980, 6, 5))

    def test_ignora_nome_do_pai_e_nome_social(self):
        texto = "NOME SOCIAL\nNOME DO PAI: JOAO SOUZA\nNOME: PEDRO SOUZA LIMA"
        self.assertEqual(pes.ler_nome(texto), "PEDRO SOUZA LIMA")

    def test_nome_pelo_arquivo(self):
        self.assertEqual(pes.nome_pelo_arquivo("RG frente - Maria da Silva.jpg"), "MARIA DA SILVA")
        self.assertIsNone(pes.nome_pelo_arquivo("cnh.pdf"))

    def test_nome_com_erro_de_ocr(self):
        self.assertTrue(pes.nome_no_texto("JOSE CARLOS EXEMPLO", "filiacao J0SE CARLOS EXEMPLO e outra"))
        self.assertFalse(pes.nome_no_texto("JOSE CARLOS EXEMPLO", "JOAO PEDRO AMARAL"))

    def test_idade_limite_23_anos_11_meses(self):
        referencia = date(2026, 12, 10)
        self.assertEqual(pes.idade_em_meses(date(2003, 1, 11), referencia), 286)  # 23a 10m
        self.assertEqual(pes.idade_em_meses(date(2002, 12, 11), referencia), 287)  # 23a 11m
        self.assertEqual(pes.idade_em_meses(date(2002, 12, 10), referencia), 288)  # 24 anos


class RegrasDasVidas(unittest.TestCase):
    def setUp(self):
        self.pasta = Pasta()
        self.pasta.add("cartao.txt", CARTAO)
        self.pasta.add("contrato.txt", "CONTRATO SOCIAL\nSocio: JOSE CARLOS EXEMPLO, portador da "
                                       "carteira de identidade")
        self.pasta.add("rg_jose.txt", identidade("JOSE CARLOS EXEMPLO", "10/05/1975"))

    def tearDown(self):
        self.pasta.fechar()

    def test_dono_conjuge_e_filho(self):
        self.pasta.add("cnh_ana.txt", "CARTEIRA NACIONAL DE HABILITACAO\nNOME\nANA PAULA EXEMPLO\n"
                                      "DATA, LOCAL E UF DE NASCIMENTO\n20/08/1978, RECIFE, PE")
        self.pasta.add("casamento.txt", "CERTIDAO DE CASAMENTO\nJOSE CARLOS EXEMPLO e ANA PAULA EXEMPLO")
        self.pasta.add("rg_pedro.txt", identidade("PEDRO EXEMPLO", "01/02/2010",
                                                  ["JOSE CARLOS EXEMPLO", "ANA PAULA EXEMPLO"]))
        c = self.pasta.analisar()

        self.assertEqual(papeis(c), {
            "JOSE CARLOS EXEMPLO": pes.TITULAR_DONO,
            "ANA PAULA EXEMPLO": pes.DEPENDENTE_CONJUGE,
            "PEDRO EXEMPLO": pes.DEPENDENTE_FILHO,
        })
        self.assertEqual(c.vidas, 3)
        self.assertEqual(c.empresa_nome, "PADARIA FICTICIA LTDA")
        self.assertEqual(c.cnpj, CNPJ_FICTICIO)
        self.assertEqual(c.sindicato, "SINTRAH-PE")
        self.assertEqual(c.tipo_empresa, emp.NORMAL)
        self.assertEqual(c.vigencia_texto, "01/12/2026")
        self.assertEqual(c.pendencias(), [])

    def test_conjuge_sem_certidao_fica_a_definir(self):
        self.pasta.add("cnh_ana.txt", "CARTEIRA NACIONAL DE HABILITACAO\nNOME\nANA PAULA EXEMPLO")
        c = self.pasta.analisar()
        self.assertEqual(papeis(c)["ANA PAULA EXEMPLO"], pes.A_DEFINIR)
        self.assertEqual(c.vidas, 1)

    def test_uniao_estavel_tambem_vale(self):
        self.pasta.add("cnh_ana.txt", "CARTEIRA NACIONAL DE HABILITACAO\nNOME\nANA PAULA EXEMPLO")
        self.pasta.add("uniao.txt", "ESCRITURA PUBLICA DE UNIAO ESTAVEL entre JOSE CARLOS EXEMPLO "
                                    "e ANA PAULA EXEMPLO")
        c = self.pasta.analisar()
        self.assertEqual(papeis(c)["ANA PAULA EXEMPLO"], pes.DEPENDENTE_CONJUGE)

    def test_filho_acima_de_23_anos_e_11_meses_nao_e_dependente(self):
        self.pasta.add("certidao_lucia.txt", "CERTIDAO DE NASCIMENTO\nNOME\nLUCIA EXEMPLO\n"
                                             "DATA DE NASCIMENTO 09/12/2002\nPAI JOSE CARLOS EXEMPLO")
        self.pasta.add("certidao_bia.txt", "CERTIDAO DE NASCIMENTO\nNOME\nBEATRIZ EXEMPLO\n"
                                           "DATA DE NASCIMENTO 11/12/2002\nPAI JOSE CARLOS EXEMPLO")
        c = self.pasta.analisar()
        self.assertEqual(papeis(c)["LUCIA EXEMPLO"], pes.A_DEFINIR)        # 24 anos
        self.assertEqual(papeis(c)["BEATRIZ EXEMPLO"], pes.DEPENDENTE_FILHO)  # 23 anos e 11 meses

    def test_filho_sem_data_de_nascimento_fica_a_definir(self):
        self.pasta.add("rg_pedro.txt", "CARTEIRA DE IDENTIDADE\nNOME\nPEDRO EXEMPLO\n"
                                       "FILIACAO\nJOSE CARLOS EXEMPLO")
        c = self.pasta.analisar()
        self.assertEqual(papeis(c)["PEDRO EXEMPLO"], pes.A_DEFINIR)
        self.assertIn("data de nascimento", c.pessoa(2).motivo)

    def test_dono_nunca_e_dependente(self):
        # A esposa também é sócia: as duas pessoas são donas, ninguém é cônjuge dependente.
        self.pasta.add("contrato2.txt", "ALTERACAO CONTRATUAL\nSocia: ANA PAULA EXEMPLO")
        self.pasta.add("rg_ana.txt", identidade("ANA PAULA EXEMPLO", "20/08/1978"))
        self.pasta.add("casamento.txt", "CERTIDAO DE CASAMENTO\nJOSE CARLOS EXEMPLO e ANA PAULA EXEMPLO")
        c = self.pasta.analisar()
        self.assertEqual(papeis(c)["ANA PAULA EXEMPLO"], pes.TITULAR_DONO)

    def test_funcionario_e_seus_dependentes(self):
        self.pasta.add("ctps.txt", "CARTEIRA DE TRABALHO DIGITAL\nNome civil\nMARCOS ANTONIO TESTE")
        self.pasta.add("fgts.txt", "FGTS DIGITAL\nTrabalhador: MARCOS ANTONIO TESTE")
        self.pasta.add("rg_filho.txt", identidade("LUCAS TESTE", "01/01/2015", ["MARCOS ANTONIO TESTE"]))
        c = self.pasta.analisar()
        self.assertEqual(papeis(c)["MARCOS ANTONIO TESTE"], pes.TITULAR_FUNCIONARIO)
        self.assertEqual(papeis(c)["LUCAS TESTE"], pes.DEPENDENTE_FILHO)
        # Há funcionário: eSocial passa a ser exigido.
        self.assertIn("Há titular funcionário: falta o eSocial", c.pendencias())

    def test_carteira_sem_fgts_nao_e_funcionario(self):
        self.pasta.add("ctps.txt", "CARTEIRA DE TRABALHO DIGITAL\nNome civil\nMARCOS ANTONIO TESTE")
        c = self.pasta.analisar()
        self.assertEqual(papeis(c)["MARCOS ANTONIO TESTE"], pes.A_DEFINIR)


class PastaFinal(unittest.TestCase):
    def test_gera_pasta_word_e_zip(self):
        pasta = Pasta()
        pasta.add("cartao.txt", CARTAO)
        pasta.add("ccmei.txt", "CERTIFICADO DA CONDICAO DE MICROEMPREENDEDOR INDIVIDUAL\n"
                               "Nome do empresario: JOSE CARLOS EXEMPLO")
        pasta.add("rg_jose.txt", identidade("JOSE CARLOS EXEMPLO", "10/05/1975"))
        pasta.add("desconhecido.txt", "texto qualquer")
        c = pasta.analisar(date(2026, 12, 21))

        destinos = {r.as_posix() for r, _ in saida.montar_plano(c)}
        self.assertIn("EMPRESA/DADOS DA EMPRESA.docx", destinos)
        self.assertIn("EMPRESA/CCMEI.txt", destinos)
        self.assertIn("EMPRESA/RG PROPRIETARIO JOSE CARLOS EXEMPLO.txt", destinos)
        self.assertIn("BENEFICIARIOS/01 - JOSE CARLOS EXEMPLO - TITULAR DONO/RG.txt", destinos)
        self.assertIn("REVISAR/desconhecido.txt", destinos)

        with tempfile.TemporaryDirectory() as destino:
            raiz, arquivo_zip = saida.gerar_pasta(c, destino)
            self.assertEqual(raiz.name, "PADARIA FICTICIA LTDA - 12345678000195")
            self.assertTrue(arquivo_zip.exists())
            from docx import Document
            tabela = Document(str(raiz / "EMPRESA" / "DADOS DA EMPRESA.docx")).tables[0]
            valores = {linha.cells[0].text: linha.cells[1].text for linha in tabela.rows}
        self.assertEqual(valores, {
            "NOME DA EMPRESA": "PADARIA FICTICIA LTDA",
            "CNPJ": CNPJ_FICTICIO,
            "VIGÊNCIA": "01/01/2027",
            "VIDAS": "1",
            "SINDICATO": "SINTRAH-PE",
        })
        pasta.fechar()


class LinhaDeComando(unittest.TestCase):
    def test_relatorio_por_subpasta(self):
        from src import main
        pasta = Pasta()
        sub = pasta.caminho / "empresa1"
        sub.mkdir()
        (sub / "cartao.txt").write_text(CARTAO, encoding="utf-8")
        saida_texto = io.StringIO()
        with contextlib.redirect_stdout(saida_texto):
            conferencias = main.executar_sistema(pasta.caminho, salvar=False)
        self.assertEqual(len(conferencias), 1)
        self.assertIn("GRUPO: empresa1", saida_texto.getvalue())
        self.assertIn("Falta CCMEI ou Contrato Social", saida_texto.getvalue())
        pasta.fechar()


if __name__ == "__main__":
    unittest.main()
