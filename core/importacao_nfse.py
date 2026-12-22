"""Mapeamento dos rótulos HTML de NFS-e para colunas do banco de dados."""

import csv
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Mapping, TypedDict

if __package__:
    from core.utils.constants import FIELDS_HTML
    from core.utils.html_parser import CampoHtml, extrair_campos_html
else:
    from utils.constants import FIELDS_HTML
    from utils.html_parser import CampoHtml, extrair_campos_html

RAIZ_PROJETO = Path(__file__).resolve().parents[1]
HTMLS_PADRAO = (
    RAIZ_PROJETO
    / "downloads/23674714000180/emitidas/2026/11/cancelada/htmls/"
    / "23044002223674714000180000000000008426116201372416.html",
    RAIZ_PROJETO
    / "downloads/23674714000180/emitidas/2026/11/gerada/htmls/"
    / "23044002223674714000180000000000009026110438206903.html",
)
SAIDA_PADRAO = RAIZ_PROJETO / "core/dados/fields_html_diferencas.csv"

_SECOES_COMPATIVEIS = {
    "identificação da nfs-e": "informações da nfs-e",
    "identificação do dps": "informações da dps",
    "tributação municipal": "issqn",
}


class DiferencaCampoHtml(TypedDict):
    arquivo: str
    tipo: str
    secao: str
    label: str
    table_field: str
    valor: str


ValorTipado = str | int | Decimal | date | datetime | None


def _normalizar(texto: str) -> str:
    return " ".join(texto.replace("\u2013", "-").replace("\u2014", "-").split()).casefold()


def _chave(secao: str, label: str) -> tuple[str, str]:
    secao_normalizada = _normalizar(secao)
    label_normalizado = _normalizar(label)
    if secao_normalizada == "identificação do dps" and label_normalizado == "número da nota":
        return "informações da nfs-e", label_normalizado
    return _SECOES_COMPATIVEIS.get(secao_normalizada, secao_normalizada), label_normalizado


def mapear_campos_tabela(campos: list[CampoHtml]) -> dict[str, str]:
    """Retorna os valores encontrados, indexados pelo ``table_field``."""
    por_chave = {
        _chave(definicao["title"], definicao["label"]): definicao
        for definicao in FIELDS_HTML
    }
    resultado: dict[str, str] = {}

    for campo in campos:
        definicao = por_chave.get(_chave(campo["secao"], campo["label"]))
        if definicao is None:
            continue

        coluna = definicao["table_field"]
        if coluna in resultado and resultado[coluna] != campo["valor"]:
            raise ValueError(
                f"Mais de um valor encontrado para o campo de tabela {coluna}: "
                f"{resultado[coluna]!r} e {campo['valor']!r}"
            )
        resultado[coluna] = campo["valor"]

    return resultado


def extrair_campos_tabela(caminho: str | Path) -> dict[str, str]:
    """Extrai de um HTML somente os campos declarados em ``FIELDS_HTML``."""
    return mapear_campos_tabela(extrair_campos_html(caminho))


def _definicoes_por_coluna() -> dict[str, dict[str, str]]:
    return {definicao["table_field"]: definicao for definicao in FIELDS_HTML}

"""
    Remover separadores de um CPF ou CNPJ (pontos, traços e barras)
"""
def _is_cpf_cnpj(string):
    import re
    cpf_pattern = r"^\d{3}\.\d{3}\.\d{3}-\d{2}$"
    cnpj_pattern = r"^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$"
    return bool(re.match(cpf_pattern, string) or re.match(cnpj_pattern, string))

def converter_valor_html(valor: str, tipo: str) -> ValorTipado:
    """Converte um valor HTML conforme o tipo declarado em ``FIELDS_HTML``."""
    texto = valor.strip()
    if texto in {"", "-"}:
        return None

    if _is_cpf_cnpj(texto):
        texto = texto.replace(".", "").replace("-", "").replace("/", "")

    if tipo in {"integer", "bigint"}:
        try:
            return int(texto)
        except ValueError as erro:
            raise ValueError(f"Valor inteiro inválido: {valor!r}") from erro

    if tipo in {"numeric", "decimal"}:
        numero = texto.replace("R$", "").replace("%", "").replace("\xa0", "")
        numero = numero.strip()
        if "," in numero:
            numero = numero.replace(".", "").replace(",", ".")
        try:
            return Decimal(numero).quantize(Decimal("0.01"))
        except InvalidOperation as erro:
            raise ValueError(f"Valor decimal inválido: {valor!r}") from erro

    if tipo in {"date", "timestamp"}:
        formatos = (
            "%Y-%m-%d %H:%M:%S%z",
            "%Y/%m/%d %H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y/%m/%dT%H:%M:%S%z",
            "%Y-%m-%d",
            "%d-%m-%Y %H:%M:%S%z",
            "%d/%m/%Y %H:%M:%S%z",
            "%d-%m-%YT%H:%M:%S%z",
            "%d/%m/%YT%H:%M:%S%z",
            "%d/%m/%Y",
        )
        for formato in formatos:
            try:
                resultado = datetime.strptime(texto, formato)
            except ValueError:
                continue
            if tipo == "date" and formato in {"%Y-%m-%d", "%d/%m/%Y"}:
                return resultado.date()
            return resultado
        raise ValueError(f"Data inválida: {valor!r}")

    if tipo == "varchar":
        return texto

    raise ValueError(f"Tipo de campo HTML não suportado: {tipo!r}")


def extrair_dados_tipados(caminho: str | Path) -> dict[str, ValorTipado]:
    """Extrai os campos configurados, convertendo cada valor pelo atributo type."""
    campos_texto = extrair_campos_tabela(caminho)
    definicoes = _definicoes_por_coluna()
    return {
        coluna: converter_valor_html(valor, definicoes[coluna]["type"])
        for coluna, valor in campos_texto.items()
    }


def _valor_json(valor: ValorTipado) -> str | int | None:
    if isinstance(valor, Decimal):
        return format(valor, ".2f")
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d %H:%M:%S%z")
    if isinstance(valor, date):
        return valor.isoformat()
    return valor


def criar_objeto_json(caminho: str | Path) -> str:
    """Cria um JSON com os ``table_field`` como chaves e valores tipados."""
    dados = extrair_dados_tipados(caminho)
    return json.dumps(
        {coluna: _valor_json(valor) for coluna, valor in dados.items()},
        ensure_ascii=False,
    )


def ler_objeto_json(
    objeto: str | bytes | Mapping[str, Any],
) -> dict[str, ValorTipado]:
    """Lê e reidrata os tipos do objeto JSON criado por ``criar_objeto_json``."""
    if isinstance(objeto, Mapping):
        dados = dict(objeto)
    else:
        dados = json.loads(objeto)

    if not isinstance(dados, dict):
        raise ValueError("O objeto JSON da NFS-e deve representar um objeto")

    definicoes = _definicoes_por_coluna()
    desconhecidos = sorted(set(dados) - set(definicoes))
    if desconhecidos:
        raise ValueError(f"Campos não declarados em FIELDS_HTML: {', '.join(desconhecidos)}")

    resultado: dict[str, ValorTipado] = {}
    for coluna, valor in dados.items():
        if valor is None:
            resultado[coluna] = None
            continue
        resultado[coluna] = converter_valor_html(str(valor), definicoes[coluna]["type"])
    return resultado


def comparar_campos_html(caminhos: list[str | Path]) -> list[DiferencaCampoHtml]:
    """Compara os rótulos da constante com os rótulos presentes nos HTMLs."""
    definicoes = {
        _chave(definicao["title"], definicao["label"]): definicao
        for definicao in FIELDS_HTML
    }
    diferencas: list[DiferencaCampoHtml] = []

    for caminho in caminhos:
        caminho = Path(caminho)
        encontrados = {
            _chave(campo["secao"], campo["label"]): campo
            for campo in extrair_campos_html(caminho)
        }

        for chave, definicao in definicoes.items():
            if chave in encontrados:
                continue
            diferencas.append(
                {
                    "arquivo": str(caminho),
                    "tipo": "AUSENTE_NO_HTML",
                    "secao": definicao["title"],
                    "label": definicao["label"],
                    "table_field": definicao["table_field"],
                    "valor": "",
                }
            )

        for chave, campo in encontrados.items():
            if chave in definicoes:
                continue
            diferencas.append(
                {
                    "arquivo": str(caminho),
                    "tipo": "AUSENTE_NA_CONSTANTE",
                    "secao": campo["secao"],
                    "label": campo["label"],
                    "table_field": "",
                    "valor": campo["valor"],
                }
            )

    return diferencas


def gerar_relatorio_diferencas(
    caminhos: list[str | Path], destino: str | Path
) -> Path:
    """Escreve em CSV as diferenças entre ``FIELDS_HTML`` e os HTMLs."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    colunas = ("arquivo", "tipo", "secao", "label", "table_field")
    with destino.open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(colunas)
        for diferenca in comparar_campos_html(caminhos):
            escritor.writerow([diferenca[coluna] for coluna in colunas])
    return destino


def main() -> None:
    destino = gerar_relatorio_diferencas(list(HTMLS_PADRAO), SAIDA_PADRAO)
    print(destino)


if __name__ == "__main__":
    main()
