from bs4 import BeautifulSoup
from bs4.element import Tag
from typing import Any, Dict, Optional


def add_tag(
        soup: BeautifulSoup, label_text: str, span_text: str, tag_after: Optional[Tag]
    ) -> BeautifulSoup:
        """Insere um par label/span antes da tag indicada."""
        if tag_after:
            chave_label = soup.new_tag("label")
            chave_label["class"] = "control-label"
            label_span = soup.new_tag("span")
            label_span.string = label_text
            chave_span = soup.new_tag("span")
            chave_span["class"] = "form-control-static texto"
            chave_span.string = span_text
            chave_label.append(label_span)

            tag_after.insert_before(chave_label)
            tag_after.insert_before(chave_span)
        return soup


def add_hidden_tag(
        soup: BeautifulSoup, label_text: str, span_text: str, tag_after: Optional[Tag]
    ) -> BeautifulSoup:
        """Insere um par label/span antes da tag indicada."""
        if tag_after:
            chave_label = soup.new_tag("label")
            chave_label["style"] = "display:none"
            label_span = soup.new_tag("span")
            label_span.string = label_text
            chave_span = soup.new_tag("span")
            chave_span["style"] = "display:none"
            chave_span.string = span_text
            chave_label.append(label_span)

            tag_after.insert_before(chave_label)
            tag_after.insert_before(chave_span)
        return soup


"""
    Método para informar uma lista de labels que deverão ser convertidos em tags ocultas com o valor correspondente,
    utilizando o método add_hidden_tag(
        soup: BeautifulSoup, label_text: str, span_text: str, tag_after: Optional[Tag]
    ) -> BeautifulSoup já implementado.
"""
def convert_labels_to_hidden_tags(
    soup: BeautifulSoup, labels: dict[str,str]
) -> BeautifulSoup:
    """Converte uma lista de labels em tags ocultas com o valor correspondente."""
    for label_text, new_text in labels.items():
        label = soup.find("label", string=lambda text: text and label_text in text)
        if label:
            input_group = label.find_next("div", class_="input-group")
            if input_group:
                span = input_group.find("span", class_="form-control-static texto numero")
                if span:
                    soup = add_hidden_tag(soup, new_text, span.get_text(strip=True), label)
        elif "ISSQN (Retido)" in label_text:
            soup = add_hidden_tag(soup, new_text, "0,0", soup.find("label", string=lambda text: text and "Valor do ISSQN" in text))
    return soup


"""
        Informar o nome da tag oculta que será manipulada.
        Os dados de código e descrição serão extraídos do span_text no formato 'código - descrição'.
    """
def add_tag_codigo_descricao(soup: BeautifulSoup, label_text: str, span_text: str, tag_after: Optional[Tag]
) -> BeautifulSoup:
    """Separa o código e a descrição de um valor no formato 'código - descrição'."""
    partes = tag_after.find_next("span", class_="form-control-static texto").get_text(strip=True).split(" - ", 1)
    if len(partes) < 2:
        if "Não informado" in partes[0]:
            partes.insert(0, "99")
            partes.append("Outras Operações")
    if tag_after:
        # Criar elementos HTML para o código
        codigo_label = soup.new_tag("label")
        codigo_label["style"] = "display:none"
        codigo_span = soup.new_tag("span")
        codigo_span.string = "Código " + label_text
        codigo_valor_span = soup.new_tag("span")
        codigo_valor_span["style"] = "display:none"
        codigo_valor_span.string = partes[0] if partes else ""
        codigo_label.append(codigo_span)

        # Criar elementos HTML para a descrição
        descricao_label = soup.new_tag("label")
        descricao_label["style"] = "display:none"
        descricao_span = soup.new_tag("span")
        descricao_span.string = "Descrição " + label_text
        descricao_valor_span = soup.new_tag("span")
        descricao_valor_span["style"] = "display:none"
        descricao_valor_span.string = partes[1] if len(partes) > 1 else ""
        descricao_label.append(descricao_span)

        tag_after.insert_before(codigo_label)
        tag_after.insert_before(codigo_valor_span)
        tag_after.insert_before(descricao_label)
        tag_after.insert_before(descricao_valor_span)
    return soup



"""
    Método para pegar o valor de uma tag que  contenha um determinado texto.
"""
def get_tag_value(
    soup: BeautifulSoup, label_text: str
) -> Optional[str]:
    """Retorna o valor de uma tag que contenha o texto especificado."""
    label = soup.find("label", string=lambda text: text and label_text in text)
    if label:
        input_group = label.find_next("div", class_="input-group")
        if input_group:
            span = input_group.find("span", class_="form-control-static texto numero")
            if span:
                return span.get_text(strip=True)
    return None


def get_image_button_class(soup: BeautifulSoup, titlebutton: str) -> Tag:
    svg_tag = soup.new_tag("svg")
    svg_tag["viewBox"] = "0 0 24 24"
    svg_tag["fill"] = "none"
    svg_tag["stroke"] = "currentColor"
    svg_tag["stroke-linecap"] = "round"
    svg_tag["stroke-linejoin"] = "round"
    if titlebutton == "Substituída":
        line_tag = soup.new_tag("line")
        line_tag["x1"] = "18"
        line_tag["y1"] = "6"
        line_tag["x2"] = "6"
        line_tag["y2"] = "18"
        svg_tag.append(line_tag)
        
        line_tag["x1"] = "6"
        line_tag["y1"] = "6"
        line_tag["x2"] = "18"
        line_tag["y2"] = "18"
        svg_tag.append(line_tag)
    elif titlebutton == "Cancelada":
        poly_tag = soup.new_tag("polyline")
        poly_tag["points"] = "17 1 21 5 17 9"
        svg_tag.append(poly_tag)
        path_tag = soup.new_tag("path")
        path_tag["d"] = "M3 11V9a4 4 0 0 1 4-4h14"
        svg_tag.append(path_tag)
        poly_tag["points"] = "7 23 3 19 7 15"
        svg_tag.append(poly_tag)
        path_tag["d"] = "M21 13v2a4 4 0 0 1-4 4H3"
        svg_tag.append(path_tag)
    else:
        poly_tag = soup.new_tag("polyline")
        poly_tag["points"] = "20 6 9 17 4 12"
        svg_tag.append(poly_tag)

    return svg_tag


def add_endereco_tag(
    soup: BeautifulSoup, tag_after: Optional[Tag]
) -> BeautifulSoup:
    """Insere um par label/span antes da tag indicada para o endereço."""
    if tag_after:
        # Painel do Tomador/Adquirente
        div_panel = soup.new_tag("div")
        div_panel["class"] = "panel panel-default panelExterno"
        
        # Título do painel do Tomador/Adquirente
        h3_tag = soup.new_tag("h3")
        h3_tag.string = "Tomador/Adquirente"
        div_panel.append(h3_tag)
        
        # Detalhes do Tomador/Adquirente
        div_body = soup.new_tag("div")
        div_body["class"] = "panel-body"
        
        # Linha 1 do Tomador/Adquirente
        div_row1 = soup.new_tag("div")
        div_row1["class"] = "row"
        
        # Coluna do Tomador/Adquirente - CNPJ/CPF
        div_col1 = soup.new_tag("div")
        div_col1["class"] = "col-md-6"
        div_form_group1 = soup.new_tag("div")
        div_form_group1["class"] = "form-group"
        label_tag1 = soup.new_tag("label")
        label_tag1["class"] = "control-label"
        label_tag1.string = "CNPJ/CPF - TOMADOR"
        span_tag1 = soup.new_tag("span")
        span_tag1["class"] = "form-control-static texto"
        span_tag1.string = ""
        div_form_group1.append(label_tag1)
        div_form_group1.append(span_tag1)
        div_col1.append(div_form_group1)
        div_row1.append(div_col1)
        
        # Coluna do Tomador/Adquirente - Inscricao Municipal
        div_col2 = soup.new_tag("div")
        div_col2["class"] = "col-md-6"
        div_form_group2 = soup.new_tag("div")
        div_form_group2["class"] = "form-group"
        label_tag2 = soup.new_tag("label")
        label_tag2["class"] = "control-label"
        label_tag2.string = "Inscrição Municipal - TOMADOR"
        span_tag2 = soup.new_tag("span")
        span_tag2["class"] = "form-control-static texto"
        span_tag2.string = ""
        div_form_group2.append(label_tag2)
        div_form_group2.append(span_tag2)
        div_col2.append(div_form_group2)
        div_row1.append(div_col2)

        # Linha 2 do Tomador/Adquirente
        div_row2 = soup.new_tag("div")
        div_row2["class"] = "row"
        
        # Coluna do Tomador/Adquirente - Razão Social
        div_col1 = soup.new_tag("div")
        div_col1["class"] = "col-md-12"
        div_form_group1 = soup.new_tag("div")
        div_form_group1["class"] = "form-group"
        label_tag1 = soup.new_tag("label")
        label_tag1["class"] = "control-label"
        label_tag1.string = "Razão Social - TOMADOR"
        span_tag1 = soup.new_tag("span")
        span_tag1["class"] = "form-control-static texto"
        span_tag1.string = "CLIENTES DIVERSOS"
        div_form_group1.append(label_tag1)
        div_form_group1.append(span_tag1)
        div_col1.append(div_form_group1)
        div_row2.append(div_col1)

        # Linha 3 do Tomador/Adquirente
        div_row3 = soup.new_tag("div")
        div_row3["class"] = "row"
        
        # Coluna do Tomador/Adquirente - Telefone
        div_col1 = soup.new_tag("div")
        div_col1["class"] = "col-md-6"
        div_form_group1 = soup.new_tag("div")
        div_form_group1["class"] = "form-group"
        label_tag1 = soup.new_tag("label")
        label_tag1["class"] = "control-label"
        label_tag1.string = "Telefone - TOMADOR"
        span_tag1 = soup.new_tag("span")
        span_tag1["class"] = "form-control-static texto"
        span_tag1.string = ""
        div_form_group1.append(label_tag1)
        div_form_group1.append(span_tag1)
        div_col1.append(div_form_group1)
        div_row3.append(div_col1)
        
        # Coluna do Tomador/Adquirente - Email
        div_col2 = soup.new_tag("div")
        div_col2["class"] = "col-md-6"
        div_form_group2 = soup.new_tag("div")
        div_form_group2["class"] = "form-group"
        label_tag2 = soup.new_tag("label")
        label_tag2["class"] = "control-label"
        label_tag2.string = "Email - TOMADOR"
        span_tag2 = soup.new_tag("span")
        span_tag2["class"] = "form-control-static texto"
        span_tag2.string = ""
        div_form_group2.append(label_tag2)
        div_form_group2.append(span_tag2)
        div_col2.append(div_form_group2)
        div_row3.append(div_col2)

        div_body.append(div_row1)
        div_body.append(div_row2)
        div_body.append(div_row3)
        div_panel.append(div_body)

        tag_after.insert_after(div_panel)
    return soup


