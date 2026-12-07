import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src import main


DOCUMENTOS_GERAIS = {
    "CNPJ",
    "Identificação do sócio",
    "eSocial",
    "FGTS",
}


class IdentificacaoETestesDePendencias(unittest.TestCase):
    def test_a_mei_com_documentos_obrigatorios(self):
        categorias = DOCUMENTOS_GERAIS | {"Documentação de MEI"}

        tipo = main.identificar_tipo_empresa(categorias)
        pendencias = main.conferir_pendencias(categorias, tipo)

        self.assertEqual(tipo, "MEI")
        self.assertEqual(pendencias, [])
        self.assertEqual(
            main.determinar_status_documentacao(tipo, pendencias, 0),
            "DOCUMENTATION IDENTIFIED",
        )

    def test_b_normal_com_documentos_obrigatorios(self):
        categorias = DOCUMENTOS_GERAIS | {"Contrato social"}

        tipo = main.identificar_tipo_empresa(categorias)
        pendencias = main.conferir_pendencias(categorias, tipo)

        self.assertEqual(tipo, "NORMAL")
        self.assertEqual(pendencias, [])
        self.assertEqual(
            main.determinar_status_documentacao(tipo, pendencias, 0),
            "DOCUMENTATION IDENTIFIED",
        )

    def test_c_mei_conhecido_sem_ccmei_tem_pendencia(self):
        # Simula tipo MEI confirmado por uma fonte confiável externa.
        pendencias = main.conferir_pendencias(DOCUMENTOS_GERAIS, "MEI")

        self.assertEqual(pendencias, ["CCMEI"])
        self.assertEqual(
            main.determinar_status_documentacao("MEI", pendencias, 0),
            "DOCUMENTATION PENDING",
        )

    def test_d_ccmei_identifica_mei_sem_contrato_social(self):
        categorias = DOCUMENTOS_GERAIS | {"Documentação de MEI"}

        tipo = main.identificar_tipo_empresa(categorias)
        pendencias = main.conferir_pendencias(categorias, tipo)

        self.assertEqual(tipo, "MEI")
        self.assertNotIn("Contrato social", pendencias)
        self.assertEqual(pendencias, [])

    def test_e_sem_documento_de_tipo_retorna_nao_identificado(self):
        tipo = main.identificar_tipo_empresa(DOCUMENTOS_GERAIS)

        self.assertEqual(tipo, "UNIDENTIFIED")
        self.assertEqual(
            main.determinar_status_documentacao(tipo, [], 0),
            "COMPANY TYPE NOT IDENTIFIED",
        )

    def test_f_ccmei_e_contrato_social_geram_conflito(self):
        categorias = DOCUMENTOS_GERAIS | {
            "Documentação de MEI",
            "Contrato social",
        }
        tipo = main.identificar_tipo_empresa(categorias)

        self.assertEqual(tipo, "CONFLICT")
        self.assertEqual(
            main.determinar_status_documentacao(tipo, [], 0),
            "CONFLICTING DOCUMENTS — MANUAL REVIEW REQUIRED",
        )


class ClassificacaoETerminal(unittest.TestCase):
    def test_nome_normaliza_acentos_underscores_e_hifens(self):
        arquivo = Path("Cóntrato_Social-de-teste.txt")

        categoria, origem = main.classificar(arquivo)

        self.assertEqual(categoria, "Contrato social")
        self.assertEqual(origem, "Nome do arquivo")

    def test_conteudo_pdf_normaliza_palavra_chave(self):
        arquivo = Path("arquivo.pdf")

        with patch.object(main, "extrair_texto_pdf", return_value="DECLARAÇÃO - eSocial"):
            categoria, origem = main.classificar(arquivo)

        self.assertEqual(categoria, "eSocial")
        self.assertEqual(origem, "Conteúdo do PDF")

    def test_conteudo_txt_classifica_documento(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "documento.txt"
            arquivo.write_text("Cadastro Nacional da Pessoa Jurídica", encoding="utf-8")

            categoria, origem = main.classificar(arquivo)

        self.assertEqual(categoria, "CNPJ")
        self.assertEqual(origem, "Conteúdo do TXT")

    def test_txt_tenta_cp1252_apos_falha_utf8(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "documento.txt"
            arquivo.write_bytes("Identificação".encode("cp1252"))

            texto = main.extrair_texto_arquivo(arquivo)

        self.assertEqual(texto, "Identificação")

    def test_categoria_de_tipo_tem_prioridade_sobre_cnpj_no_pdf(self):
        arquivo = Path("arquivo.pdf")

        with patch.object(
            main,
            "extrair_texto_pdf",
            return_value="CCMEI CNPJ Microempreendedor Individual",
        ):
            categoria, origem = main.classificar(arquivo)

        self.assertEqual(categoria, "Documentação de MEI")
        self.assertEqual(origem, "Conteúdo do PDF")

    def test_pdf_ilegivel_preserva_mensagem_de_erro(self):
        arquivo = Path("arquivo.pdf")
        saida = io.StringIO()

        with patch.object(main, "PdfReader", side_effect=ValueError("PDF inválido")):
            with contextlib.redirect_stdout(saida):
                texto = main.extrair_texto_pdf(arquivo)

        self.assertEqual(texto, "")
        self.assertIn("Erro ao ler PDF arquivo.pdf: PDF inválido", saida.getvalue())

    def test_g_arquivo_desconhecido_pede_revisao_sem_mudar_tipo(self):
        with tempfile.TemporaryDirectory() as pasta:
            entrada = Path(pasta)
            for nome in (
                "CCMEI.pdf",
                "CNPJ.txt",
                "CNH_socio.txt",
                "eSocial.txt",
                "FGTS.txt",
                "documento_desconhecido.txt",
            ):
                (entrada / nome).touch()

            saida = io.StringIO()
            with patch.object(main, "PASTA_ENTRADA", entrada):
                with contextlib.redirect_stdout(saida):
                    main.listar_documentos()

        relatorio = saida.getvalue()
        self.assertIn("Tipo de empresa detectado: MEI", relatorio)
        self.assertIn("Arquivos não classificados para revisão manual", relatorio)
        self.assertIn("documento_desconhecido.txt", relatorio)
        self.assertIn("STATUS: DOCUMENTATION PENDING", relatorio)


if __name__ == "__main__":
    unittest.main()
