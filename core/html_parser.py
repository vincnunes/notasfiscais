"""Extração dos campos exibidos na visualização HTML da NFS-e Nacional."""

from pathlib import Path
from typing import TypedDict

from bs4 import BeautifulSoup
from bs4.element import Tag


class CampoHtml(TypedDict):
    secao: str
    label: str
    valor: str


def _texto(elemento: Tag) -> str:
    return " ".join(elemento.get_text(" ", strip=True).split())


def _secao_do_rotulo(label: Tag) -> str:
    for ancestral in label.parents:
        if not isinstance(ancestral, Tag):
            continue
        titulo = ancestral.find(["h3", "h4"], class_="panel-title", recursive=False)
        if isinstance(titulo, Tag):
            return _texto(titulo)
    raise ValueError(f"Seção do rótulo não encontrada: {_texto(label)}")


def _valor_do_rotulo(label: Tag) -> str:
    proximo = label.find_next_sibling()
    if not isinstance(proximo, Tag):
        raise ValueError(f"Valor não encontrado para o rótulo: {_texto(label)}")
    classes = proximo.get_attribute_list("class")
    estilo = label.get("style")
    estilo_do_rotulo = estilo.replace(" ", "").casefold() if isinstance(estilo, str) else ""
    if proximo.name == "span" and (
        "form-control-static" in classes or "display:none" in estilo_do_rotulo
    ):
        return _texto(proximo)
    valor = proximo.select_one(".form-control-static.texto")
    if isinstance(valor, Tag):
        return _texto(valor)
    raise ValueError(f"Valor não encontrado para o rótulo: {_texto(label)}")


def extrair_campos_html(caminho: str | Path) -> list[CampoHtml]:
    """Retorna todos os rótulos e valores, preservando a seção e a ordem."""
    caminho = Path(caminho)
    soup = BeautifulSoup(caminho.read_text(encoding="utf-8"), "html.parser")
    principal = soup.select_one("#main-content")
    if principal is None:
        raise ValueError(f"Conteúdo principal da NFS-e não encontrado em {caminho}")

    campos: list[CampoHtml] = []
    for label in principal.select("label"):
        if not isinstance(label, Tag):
            continue
        try:
            campos.append(
                {
                    "secao": _secao_do_rotulo(label),
                    "label": _texto(label),
                    "valor": _valor_do_rotulo(label),
                }
            )
        except ValueError as erro:
            raise ValueError(f"{erro} em {caminho}") from erro

    if not campos:
        raise ValueError(f"Nenhum campo de NFS-e encontrado em {caminho}")
    return campos


if __name__ == "__main__":
    caminho = (
        "/Users/viniciusnunes/desenvolvimento/emissor_nfse/downloads/"
        "23674714000180/emitidas/2026/11/cancelada/htmls/"
        "23044002223674714000180000000000008426116201372416.html"
    )

    try:
        campos = extrair_campos_html(caminho)
        for campo in campos:
            print(campo)
    except ValueError as e:
        print(f"Erro ao processar {caminho}: {e}")