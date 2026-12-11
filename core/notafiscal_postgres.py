
"""Persistência de campos de NFS-e usando uma conexão PostgreSQL DB-API."""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING

from dotenv import load_dotenv
from psycopg import connect, sql

if TYPE_CHECKING:
    from core.html_parser import CampoHtml

if __package__:
    from core.html_parser import extrair_campos_html
    from core.importacao_nfse import (
        HTMLS_PADRAO,
        ValorTipado,
        criar_objeto_json,
        ler_objeto_json,
        mapear_campos_tabela,
    )
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from html_parser import extrair_campos_html
    from importacao_nfse import (
        HTMLS_PADRAO,
        ValorTipado,
        criar_objeto_json,
        ler_objeto_json,
        mapear_campos_tabela,
    )

load_dotenv()


def _valor_obrigatorio(campos: Mapping[str, ValorTipado], coluna: str) -> ValorTipado:
    valor = campos.get(coluna, "")
    if valor is None or valor == "" or valor == "-":
        raise ValueError(f"Campo de tabela obrigatório não encontrado: {coluna}")
    return valor


def inserir_nota(conexao, campos: list[CampoHtml]) -> None:
    """Insere uma nota; a transação e o fechamento pertencem ao chamador."""
    dados = mapear_campos_tabela(campos)
    _valor_obrigatorio(dados, "chaveacesso")
    _valor_obrigatorio(dados, "numero")
    colunas = list(dados)
    valores = list(dados.values())
    colunas.append("campos_html")
    valores.append(json.dumps(campos, ensure_ascii=False))

    consulta = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
        sql.Identifier("financeiro", "tb_notafiscal"),
        sql.SQL(", ").join(sql.Identifier(coluna) for coluna in colunas),
        sql.SQL(", ").join(
            [sql.Placeholder() for _ in dados]
            + [sql.SQL("%s::jsonb")]
        ),
    )
    with conexao.cursor() as cursor:
        cursor.execute(consulta, tuple(valores))


def inserir_objeto_json(conexao, objeto_json: str | bytes | dict) -> None:
    """Insere no PostgreSQL um objeto criado por ``criar_objeto_json``."""
    dados = ler_objeto_json(objeto_json)
    _valor_obrigatorio(dados, "chaveacesso")
    _valor_obrigatorio(dados, "numero")
    if not dados:
        raise ValueError("O objeto JSON da NFS-e está vazio")
    print(dados)
    colunas = list(dados)
    consulta = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
        sql.Identifier("financeiro", "tb_notafiscal"),
        sql.SQL(", ").join(sql.Identifier(coluna) for coluna in colunas),
        sql.SQL(", ").join(sql.Placeholder() for _ in colunas),
    )
    
    with conexao.cursor() as cursor:
        cursor.execute(consulta, tuple(dados.values()))


def importar_htmls(conexao, diretorio: str | Path) -> int:
    """Insere os HTMLs de um diretório, sem efetuar commit ou rollback."""
    diretorio = Path(diretorio)
    if not diretorio.is_dir():
        raise NotADirectoryError(f"Diretório de HTMLs não encontrado: {diretorio}")
    arquivos = sorted(diretorio.glob("*.html"))
    if not arquivos:
        raise ValueError(f"Nenhum arquivo .html encontrado em {diretorio}")
    for arquivo in arquivos:
        inserir_nota(conexao, extrair_campos_html(arquivo))
    return len(arquivos)


def main() -> None:
    """Importa o HTML padrão sem receber argumentos de linha de comando."""
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("Configure a variável de ambiente DATABASE_URL")

    caminho = HTMLS_PADRAO[0]
    objeto_json = criar_objeto_json(caminho)
    with connect(database_url) as conexao:
        inserir_objeto_json(conexao, objeto_json)
    print(f"NFS-e importada: {caminho}")


if __name__ == "__main__":
    main()