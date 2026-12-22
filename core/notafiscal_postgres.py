
"""Persistência de campos de NFS-e usando uma conexão PostgreSQL DB-API."""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING

from psycopg import connect, sql

if TYPE_CHECKING:
    from core.utils.html_parser import CampoHtml

if __package__:
    from core.utils.constants import RAIZ_PROJETO
    from core.utils.criptografia_env import obter_variavel_protegida

    ARQUIVOS_HTML_PADRAO = RAIZ_PROJETO / "downloads" / "23674714000180" / "emitidas"
    from core.utils.html_parser import extrair_campos_html
    from core.importacao_nfse import (
        HTMLS_PADRAO,
        ValorTipado,
        criar_objeto_json,
        ler_objeto_json,
        mapear_campos_tabela,
    )
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from utils.constants import RAIZ_PROJETO
    from utils.criptografia_env import obter_variavel_protegida

    ARQUIVOS_HTML_PADRAO = RAIZ_PROJETO / "downloads" / "23674714000180" / "emitidas"
    from utils.html_parser import extrair_campos_html
    from importacao_nfse import (
        HTMLS_PADRAO,
        ValorTipado,
        criar_objeto_json,
        ler_objeto_json,
        mapear_campos_tabela,
    )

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


def atualizar_objeto_json(conexao, objeto_json: str | bytes | dict) -> None:
    """Atualiza as colunas presentes no JSON pela chave de acesso."""
    dados = ler_objeto_json(objeto_json)
    chaveacesso = _valor_obrigatorio(dados, "chaveacesso")
    _valor_obrigatorio(dados, "numero")
    del dados["chaveacesso"]
    consulta = sql.SQL("UPDATE {} SET {} WHERE {} = %s").format(
        sql.Identifier("financeiro", "tb_notafiscal"),
        sql.SQL(", ").join(
            sql.SQL("{} = {}").format(sql.Identifier(coluna), sql.Placeholder())
            for coluna in dados
        ),
        sql.Identifier("chaveacesso"),
    )
    with conexao.cursor() as cursor:
        cursor.execute(consulta, (*dados.values(), chaveacesso))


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
    database_url = obter_variavel_protegida("DATABASE_URL_LOCAL")

    caminho = ARQUIVOS_HTML_PADRAO / "2026" / "12"
    arquivos_html = sorted(Path(caminho).rglob("*.html"))
    if not arquivos_html:
        arquivos_html = list(HTMLS_PADRAO[:1])
    for arquivo in arquivos_html:
        objeto_json = criar_objeto_json(arquivo)
        with connect(database_url) as conexao:
            dados = ler_objeto_json(objeto_json)
            chaveacesso = dados.get("chaveacesso")
            with conexao.cursor() as cursor:
                cursor.execute(
                    "SELECT 1 FROM financeiro.tb_notafiscal WHERE chaveacesso = %s",
                    (chaveacesso,),
                )
                if cursor.fetchone():
                    print(f"NFS-e já existe no banco: {arquivo}")
                    atualizar_objeto_json(conexao, objeto_json)
                else:
                    inserir_objeto_json(conexao, objeto_json)
        print(f"NFS-e importada: {arquivo}")


if __name__ == "__main__":
    main()