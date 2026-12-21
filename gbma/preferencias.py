"""Configurações e histórico, salvos só no computador do usuário."""

import json
import os
from datetime import datetime
from pathlib import Path


def pasta_dados():
    base = os.environ.get("APPDATA")
    pasta = Path(base) / "GBMA Seguros" if base else Path.home() / ".gbma"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def _ler(nome, padrao):
    arquivo = pasta_dados() / nome
    try:
        return json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def _gravar(nome, dados):
    (pasta_dados() / nome).write_text(
        json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8"
    )


CONFIG_PADRAO = {
    "pasta_saida": str(Path.home() / "Downloads"),
    "gerar_zip": True,
    "tesseract": "",
}


def ler_config():
    config = dict(CONFIG_PADRAO)
    config.update(_ler("config.json", {}))
    return config


def gravar_config(config):
    _gravar("config.json", config)


def ler_historico():
    return _ler("historico.json", [])


def registrar_historico(conferencia, situacao, pasta=""):
    historico = ler_historico()
    historico.insert(0, {
        "data": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "empresa": conferencia.empresa_nome,
        "cnpj": conferencia.cnpj,
        "vidas": conferencia.vidas,
        "vigencia": conferencia.vigencia_texto,
        "sindicato": conferencia.sindicato,
        "situacao": situacao,
        "pasta": str(pasta),
    })
    _gravar("historico.json", historico[:200])
