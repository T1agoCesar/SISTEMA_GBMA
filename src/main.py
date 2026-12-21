# =============================================
# SISTEMA GBMA SEGUROS - CONFERÊNCIA PELA LINHA DE COMANDO
#
# Alternativa ao aplicativo (python iniciar.py): lê cada subpasta de
# "entrada" como uma empresa e gera um relatório em texto.
# Não move, não apaga e não altera nenhum documento.
# =============================================

import sys
from datetime import datetime
from pathlib import Path

PASTA_PROJETO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PASTA_PROJETO))

from gbma import documentos as doc  # noqa: E402
from gbma import empresa as emp  # noqa: E402
from gbma import pessoas as pes  # noqa: E402
from gbma.conferencia import analisar  # noqa: E402
from gbma.sindicatos import carregar_listas_sindicatos  # noqa: E402
from gbma.textos import configurar_tesseract, ocr_disponivel  # noqa: E402

PASTA_ENTRADA = PASTA_PROJETO / "entrada"
PASTA_RELATORIOS = PASTA_PROJETO / "relatorios"
PASTA_LOGS = PASTA_PROJETO / "logs"
NOME_GRUPO_AVULSOS = "(arquivos soltos na pasta entrada)"


def relatorio_empresa(nome_grupo, conferencia):
    """Linhas do relatório de uma empresa."""
    c = conferencia
    linhas = ["=" * 50, f"GRUPO: {nome_grupo}", "=" * 50]
    linhas.append(f"Empresa:   {c.empresa_nome or 'não encontrada'}")
    linhas.append(f"CNPJ:      {c.cnpj or 'não encontrado'}")
    linhas.append(f"Tipo:      {emp.NOMES_TIPO_EMPRESA[c.tipo_empresa]}")
    linhas.append(f"Vigência:  {c.vigencia_texto} (entrada {c.data_entrada:%d/%m/%Y})")
    linhas.append(f"Vidas:     {c.vidas}")
    linhas.append(f"Sindicato: {c.sindicato or '—'} ({c.mensagem_sindicato})")
    linhas.append("")
    linhas.append("Arquivos:")
    for d in c.documentos:
        linhas.append(f"  - {d.nome}: {d.nome_tipo} [{d.origem_tipo}; {d.origem_leitura}]")
    linhas.append("")
    linhas.append("Pessoas:")
    if not c.pessoas:
        linhas.append("  Nenhuma")
    for p in c.pessoas:
        titular = c.pessoa(p.titular_id)
        extra = f" de {titular.nome}" if titular and p.papel in pes.DEPENDENTES else ""
        linhas.append(f"  - {p.nome}: {pes.NOMES_PAPEIS[p.papel]}{extra} ({p.motivo})")
    linhas.append("")
    pendencias = c.pendencias()
    linhas.append("Pendências:" if pendencias else "Pendências: nenhuma")
    linhas.extend(f"  [!] {item}" for item in pendencias)
    linhas.append("")
    return linhas


def grupos_de_entrada(pasta):
    grupos = []
    for subpasta in sorted(p for p in pasta.iterdir() if p.is_dir()):
        grupos.append((subpasta.name, [subpasta]))
    avulsos = sorted(p for p in pasta.iterdir() if p.is_file() and p.name != ".gitkeep")
    if avulsos:
        grupos.append((NOME_GRUPO_AVULSOS, avulsos))
    return grupos


def executar_sistema(pasta_entrada=PASTA_ENTRADA, salvar=True):
    configurar_tesseract()
    linhas = [
        "=" * 50, "       SISTEMA GBMA SEGUROS", "=" * 50,
        f"Data e hora: {datetime.now():%d/%m/%Y %H:%M:%S}",
        "Resultado automático: confira os documentos antes de usar.",
        f"OCR (imagens e PDF escaneado): {'disponível' if ocr_disponivel() else 'NÃO instalado'}",
        "",
    ]
    if not pasta_entrada.exists():
        print("A pasta de entrada não foi encontrada.")
        return []

    listas = carregar_listas_sindicatos()
    grupos = grupos_de_entrada(pasta_entrada)
    if not grupos:
        print("Nenhum documento encontrado na pasta de entrada.")
        return []

    conferencias = []
    for nome, caminhos in grupos:
        conferencia = analisar(caminhos, listas_sindicatos=listas)
        conferencias.append(conferencia)
        linhas.extend(relatorio_empresa(nome, conferencia))

    print("\n".join(linhas))
    if salvar:
        PASTA_RELATORIOS.mkdir(exist_ok=True)
        caminho = PASTA_RELATORIOS / f"relatorio_{datetime.now():%Y-%m-%d_%H%M%S}.txt"
        caminho.write_text("\n".join(linhas), encoding="utf-8")
        PASTA_LOGS.mkdir(exist_ok=True)
        total = sum(len(c.documentos) for c in conferencias)
        with open(PASTA_LOGS / "historico.log", "a", encoding="utf-8") as log:
            # não grava nomes de empresas nem de arquivos
            log.write(
                f"{datetime.now():%Y-%m-%d %H:%M:%S} | empresas: {len(conferencias)} | "
                f"arquivos: {total} | relatório: {caminho.name}\n"
            )
        print(f"\nRelatório salvo em: {caminho}")
    return conferencias


if __name__ == "__main__":
    executar_sistema()
