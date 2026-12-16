import json
from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from core import notafiscal_postgres
from core.importacao_nfse import (
    converter_valor_html,
    criar_objeto_json,
    extrair_dados_tipados,
)
from core.notafiscal_postgres import inserir_objeto_json

HTML_TIPADO = """\
<div id="main-content">
  <div class="panelExterno">
    <h3 class="panel-title">Informações da NFS-e</h3>
    <label class="control-label">Chave de acesso</label>
    <span class="form-control-static texto">123</span>
    <label class="control-label">Número da Nota</label>
    <span class="form-control-static texto">73</span>
    <label class="control-label">Código FINALIDADE</label>
    <span class="form-control-static texto">-</span>
  </div>
  <div class="panelExterno">
    <h3 class="panel-title">ISSQN</h3>
    <label class="control-label">VALOR_SERVICO</label>
    <span class="form-control-static texto">2.899,80</span>
  </div>
  <div class="panelExterno">
    <h3 class="panel-title">Evento de Cancelamento de NFS-e</h3>
    <label class="control-label">Data do Evento</label>
    <span class="form-control-static texto">2026-11-06 16:11:43-0300</span>
  </div>
</div>
"""


def test_converte_tipos_declarados_em_fields_html():
    assert converter_valor_html("2.899,80", "numeric") == Decimal("2899.80")
    assert converter_valor_html("620310004", "integer") == 620310004
    assert converter_valor_html("2026-11-06 16:11:43-0300", "timestamp").utcoffset()
    assert converter_valor_html("-", "integer") is None


def test_cria_e_reconstroi_json_com_chaves_table_field_e_tipos(tmp_path):
    caminho = tmp_path / "nota.html"
    caminho.write_text(HTML_TIPADO, encoding="utf-8")

    dados = extrair_dados_tipados(caminho)
    assert dados["valorservicos"] == Decimal("2899.80")
    assert dados["codigoindicadorfinalidadenfse"] is None
    assert isinstance(dados["datacancelamento"], datetime)

    objeto = criar_objeto_json(caminho)
    assert json.loads(objeto) == {
        "chaveacesso": "123",
        "numero": "73",
        "codigoindicadorfinalidadenfse": None,
        "valorservicos": "2899.80",
        "datacancelamento": "2026-11-06 16:11:43-0300",
    }


def test_insere_campos_lidos_do_json_com_valores_parametrizados(tmp_path):
    caminho = tmp_path / "nota.html"
    caminho.write_text(HTML_TIPADO, encoding="utf-8")
    conexao = MagicMock()
    cursor = conexao.cursor.return_value.__enter__.return_value

    inserir_objeto_json(conexao, criar_objeto_json(caminho))

    consulta, parametros = cursor.execute.call_args.args
    assert '"financeiro"."tb_notafiscal"' in consulta.as_string(None)
    assert parametros[3] == Decimal("2899.80")
    assert isinstance(parametros[4], datetime)


def test_insercao_rejeita_campo_json_desconhecido():
    conexao = MagicMock()
    with pytest.raises(ValueError, match="não declarados"):
        inserir_objeto_json(conexao, '{"campo_inexistente":"valor"}')


def test_atualiza_campos_tipados_do_json_pela_chave_de_acesso(tmp_path):
    caminho = tmp_path / "nota.html"
    caminho.write_text(HTML_TIPADO, encoding="utf-8")
    conexao = MagicMock()
    cursor = conexao.cursor.return_value.__enter__.return_value

    notafiscal_postgres.atualizar_objeto_json(conexao, criar_objeto_json(caminho))

    consulta, parametros = cursor.execute.call_args.args
    assert consulta.as_string(None) == (
        'UPDATE "financeiro"."tb_notafiscal" SET "numero" = %s, '
        '"codigoindfinalidade" = %s, "valorservicos" = %s, '
        '"datacancelamento" = %s WHERE "chaveacesso" = %s'
    )
    assert parametros == (
        "73", None, Decimal("2899.80"),
        datetime.fromisoformat("2026-11-06T16:11:43-03:00"), "123",
    )
    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()


@pytest.mark.parametrize(
    "objeto, erro",
    [
        ('{"numero":"73"}', "chaveacesso"),
        ('{"chaveacesso":"123"}', "numero"),
        ('{"chaveacesso":"123","numero":"73","desconhecido":"x"}', "não declarados"),
    ],
)
def test_atualizacao_rejeita_json_invalido(objeto, erro):
    conexao = MagicMock()
    with pytest.raises(ValueError, match=erro):
        notafiscal_postgres.atualizar_objeto_json(conexao, objeto)
    conexao.cursor.assert_not_called()


def test_main_atualiza_registro_existente(monkeypatch, tmp_path):
    caminho = tmp_path / "2026" / "12"
    caminho.mkdir(parents=True)
    arquivo = caminho / "nota.html"
    arquivo.write_text(HTML_TIPADO, encoding="utf-8")
    conexao = MagicMock()
    cursor = conexao.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (1,)
    contexto = MagicMock()
    contexto.__enter__.return_value = conexao
    monkeypatch.setenv("DATABASE_URL", "postgresql://exemplo/teste")
    monkeypatch.setattr(notafiscal_postgres, "connect", MagicMock(return_value=contexto))
    monkeypatch.setattr(notafiscal_postgres, "ARQUIVOS_HTML_PADRAO", tmp_path)

    notafiscal_postgres.main()

    assert cursor.execute.call_count == 2
    consulta, parametros = cursor.execute.call_args.args
    assert consulta.as_string(None).startswith('UPDATE "financeiro"."tb_notafiscal"')
    assert parametros[-1] == "123"
    assert isinstance(parametros[-2], datetime)


def test_main_importa_html_padrao_sem_argumentos(monkeypatch):
    conexao = MagicMock()
    contexto = MagicMock()
    contexto.__enter__.return_value = conexao
    conectar = MagicMock(return_value=contexto)
    criar_json = MagicMock(return_value='{"chaveacesso":"123","numero":"73"}')
    inserir = MagicMock()
    monkeypatch.setenv("DATABASE_URL", "postgresql://exemplo/teste")
    monkeypatch.setattr(notafiscal_postgres, "connect", conectar)
    monkeypatch.setattr(notafiscal_postgres, "criar_objeto_json", criar_json)
    monkeypatch.setattr(notafiscal_postgres, "inserir_objeto_json", inserir)

    notafiscal_postgres.main()

    criar_json.assert_called_once_with(notafiscal_postgres.HTMLS_PADRAO[0])
    conectar.assert_called_once_with("postgresql://exemplo/teste")
    inserir.assert_called_once_with(conexao, '{"chaveacesso":"123","numero":"73"}')
