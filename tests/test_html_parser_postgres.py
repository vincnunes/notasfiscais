import json
from unittest.mock import MagicMock

import pytest

from core.utils.html_parser import extrair_campos_html
from core.importacao_nfse import (
    comparar_campos_html,
    extrair_campos_tabela,
    gerar_relatorio_diferencas,
)
from core.notafiscal_postgres import importar_htmls, inserir_nota

HTML = """
<div id="main-content">
  <div class="panelExterno">
    <h3 class="panel-title">Identificação da NFS-e</h3>
    <div class="form-group">
      <label class="control-label"><span>Chave de acesso</span></label>
      <span class="form-control-static texto">123</span>
    </div>
    <div class="form-group">
      <label class="control-label">Versão</label>
      <span class="form-control-static texto">1.01</span>
    </div>
  </div>
  <div class="panelExterno">
    <h3 class="panel-title">Identificação do DPS</h3>
    <div class="form-group">
      <label class="control-label">Número da Nota</label>
      <span class="form-control-static texto">73</span>
      <label class="control-label">Número</label>
      <span class="form-control-static texto">311</span>
    </div>
    <div class="form-group">
      <label class="control-label">Versão</label>
      <span class="form-control-static texto">1.02</span>
    </div>
  </div>
  <div class="panelExterno">
    <h3 class="panel-title">Tributação Municipal</h3>
    <div class="form-group">
      <label class="control-label">Valor do Serviço</label>
      <div class="input-group">
        <span class="input-group-addon">R$</span>
        <span class="form-control-static texto numero"> 2.899,80 </span>
      </div>
    </div>
    <div class="form-group">
      <label class="control-label">Observação</label>
      <span class="form-control-static texto">linha 1<br>linha 2</span>
    </div>
  </div>
</div>
"""


def test_extrai_pares_por_secao_sem_perder_labels_repetidos(tmp_path):
    caminho = tmp_path / "nota.html"
    caminho.write_text(HTML, encoding="utf-8")
    campos = extrair_campos_html(caminho)

    assert campos == [
        {"secao": "Identificação da NFS-e", "label": "Chave de acesso", "valor": "123"},
        {"secao": "Identificação da NFS-e", "label": "Versão", "valor": "1.01"},
        {"secao": "Identificação do DPS", "label": "Número da Nota", "valor": "73"},
        {"secao": "Identificação do DPS", "label": "Número", "valor": "311"},
        {"secao": "Identificação do DPS", "label": "Versão", "valor": "1.02"},
        {"secao": "Tributação Municipal", "label": "Valor do Serviço", "valor": "2.899,80"},
        {"secao": "Tributação Municipal", "label": "Observação", "valor": "linha 1 linha 2"},
    ]


def test_html_invalido_ou_valor_ausente_gera_erro(tmp_path):
    caminho = tmp_path / "nota.html"
    caminho.write_text("<html></html>", encoding="utf-8")
    with pytest.raises(ValueError, match="Conteúdo principal"):
        extrair_campos_html(caminho)
    caminho.write_text(HTML.replace('class="form-control-static texto">123', 'class="outro">123'))
    with pytest.raises(ValueError, match="Valor não encontrado"):
        extrair_campos_html(caminho)


def test_preserva_labels_repetidos_na_mesma_secao_e_valor_vazio(tmp_path):
    caminho = tmp_path / "nota.html"
    repetido = """
    <div class="form-group">
      <label class="control-label">Observação</label>
      <span class="form-control-static texto"></span>
    </div>
    """
    caminho.write_text(HTML.replace("</div>\n</div>\n", repetido + "</div>\n</div>\n"))
    campos = extrair_campos_html(caminho)
    observacoes = [campo["valor"] for campo in campos if campo["label"] == "Observação"]
    assert observacoes == ["linha 1 linha 2", ""]


def test_extrai_labels_ocultos_e_paineis_de_cancelamento_para_table_field(tmp_path):
    html = """
    <div id="main-content">
      <div class="panel panel-default panelExterno">
        <h3 class="panel-title">Informações da NFS-e</h3>
        <label style="display:none"><span>Código SITUACAO</span></label>
        <span style="display:none">100</span>
        <label class="control-label">Chave de acesso</label>
        <span class="form-control-static texto">123</span>
      </div>
      <div class="panel panel-default">
        <h3 class="panel-title">Evento de Cancelamento de NFS-e</h3>
        <label class="control-label">Autor do Evento</label>
        <span class="form-control-static texto">23.674.714/0001-80</span>
      </div>
    </div>
    """
    caminho = tmp_path / "nota.html"
    caminho.write_text(html, encoding="utf-8")

    assert extrair_campos_tabela(caminho) == {
        "codigosituacao": "100",
        "chaveacesso": "123",
        "autorcancelamento": "23.674.714/0001-80",
    }


def test_compara_labels_por_secao_e_gera_csv_sem_valores_fiscais(tmp_path):
    caminho = tmp_path / "nota.html"
    caminho.write_text(
        """
        <div id="main-content">
          <div class="panel panel-default panelExterno">
            <h3 class="panel-title">Informações da NFS-e</h3>
            <label style="display:none"><span>Código SITUACAO</span></label>
            <span style="display:none">100</span>
            <label class="control-label">Rótulo não mapeado</label>
            <span class="form-control-static texto">dado sensível</span>
          </div>
        </div>
        """,
        encoding="utf-8",
    )

    diferencas = comparar_campos_html([caminho])
    assert any(item["tipo"] == "AUSENTE_NO_HTML" for item in diferencas)
    assert {
        (item["tipo"], item["label"])
        for item in diferencas
        if item["tipo"] == "AUSENTE_NA_CONSTANTE"
    } == {("AUSENTE_NA_CONSTANTE", "Rótulo não mapeado")}

    saida = gerar_relatorio_diferencas([caminho], tmp_path / "dados" / "diferencas.csv")
    conteudo = saida.read_text(encoding="utf-8")
    assert "Rótulo não mapeado" in conteudo
    assert "dado sensível" not in conteudo


def test_importa_com_parametros_e_deixa_transacao_para_chamador(tmp_path):
    (tmp_path / "nota.html").write_text(HTML, encoding="utf-8")
    conexao = MagicMock()
    cursor = conexao.cursor.return_value.__enter__.return_value

    assert importar_htmls(conexao, tmp_path) == 1
    sql, parametros = cursor.execute.call_args.args
    comando = sql.as_string(None)
    assert '"financeiro"."tb_notafiscal"' in comando
    assert '"chaveacesso"' in comando
    assert '"numero"' in comando
    assert parametros[:2] == ("123", "73")
    assert json.loads(parametros[-1]) == extrair_campos_html(tmp_path / "nota.html")
    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()


def test_erros_de_importacao_e_banco_sao_propagados(tmp_path):
    conexao = MagicMock()
    with pytest.raises(ValueError, match="Nenhum arquivo"):
        importar_htmls(conexao, tmp_path)
    with pytest.raises(NotADirectoryError):
        importar_htmls(conexao, tmp_path / "ausente")
    with pytest.raises(ValueError, match="chaveacesso"):
        inserir_nota(conexao, [])
    (tmp_path / "nota.html").write_text(HTML, encoding="utf-8")
    cursor = conexao.cursor.return_value.__enter__.return_value
    cursor.execute.side_effect = RuntimeError("erro SQL")
    with pytest.raises(RuntimeError, match="erro SQL"):
        importar_htmls(conexao, tmp_path)
