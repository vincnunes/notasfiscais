from unittest.mock import MagicMock

from cryptography.fernet import Fernet
from dotenv import dotenv_values

from core import notafiscal_postgres
from core.utils.criptografia_env import (
    PREFIXO_CRIPTOGRAFADO,
    criptografar_arquivo_env,
    criptografar_valor,
    descriptografar_valor,
    obter_variavel_protegida,
)


def test_criptografa_e_descriptografa_valor():
    chave = Fernet.generate_key()
    valor_cifrado = criptografar_valor("postgresql://usuario:senha@localhost/base", chave)

    assert valor_cifrado.startswith(PREFIXO_CRIPTOGRAFADO)
    assert (
        descriptografar_valor(valor_cifrado, chave)
        == "postgresql://usuario:senha@localhost/base"
    )
    assert criptografar_valor(valor_cifrado, chave) == valor_cifrado


def test_criptografa_variaveis_no_env_sem_alterar_chave(monkeypatch, tmp_path):
    arquivo_env = tmp_path / ".env"
    arquivo_env.write_text(
        "NFSE_SENHA=segredo\nDATABASE_URL=postgresql://usuario:senha@localhost/base\n",
        encoding="utf-8",
    )
    arquivo_chave = tmp_path / ".env.key"
    monkeypatch.delenv("NFSE_ENCRYPTION_KEY", raising=False)

    alteradas = criptografar_arquivo_env(arquivo_env, caminho_chave=arquivo_chave)

    assert alteradas == ("NFSE_SENHA", "DATABASE_URL")
    valores = dotenv_values(arquivo_env)
    chave = arquivo_chave.read_bytes()
    assert descriptografar_valor(valores["NFSE_SENHA"], chave) == "segredo"
    assert (
        descriptografar_valor(valores["DATABASE_URL"], chave)
        == "postgresql://usuario:senha@localhost/base"
    )
    assert arquivo_chave.stat().st_mode & 0o777 == 0o600


def test_obtem_variavel_cifrada(monkeypatch, tmp_path):
    chave = Fernet.generate_key()
    arquivo_env = tmp_path / ".env"
    arquivo_env.write_text(
        f"DATABASE_URL={criptografar_valor('postgresql://localhost/base', chave)}\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("NFSE_ENCRYPTION_KEY", chave.decode("ascii"))

    assert (
        obter_variavel_protegida("DATABASE_URL", arquivo_env=arquivo_env)
        == "postgresql://localhost/base"
    )


def test_mantem_compatibilidade_com_valor_plaintext(monkeypatch, tmp_path):
    arquivo_env = tmp_path / ".env"
    arquivo_env.write_text("DATABASE_URL=postgresql://localhost/base\n", encoding="utf-8")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    assert (
        obter_variavel_protegida("DATABASE_URL", arquivo_env=arquivo_env)
        == "postgresql://localhost/base"
    )


def test_conexao_postgres_recebe_url_descriptografada(monkeypatch, tmp_path):
    chave = Fernet.generate_key()
    database_url = "postgresql://usuario:senha@localhost/base"
    caminho = tmp_path / "2026" / "12"
    caminho.mkdir(parents=True)
    (caminho / "nota.html").write_text("<html></html>", encoding="utf-8")
    conexao = MagicMock()
    contexto = MagicMock()
    contexto.__enter__.return_value = conexao
    conectar = MagicMock(return_value=contexto)

    monkeypatch.setenv(
        "DATABASE_URL",
        criptografar_valor(database_url, chave),
    )
    monkeypatch.setenv("NFSE_ENCRYPTION_KEY", chave.decode("ascii"))
    monkeypatch.setattr(notafiscal_postgres, "ARQUIVOS_HTML_PADRAO", tmp_path)
    monkeypatch.setattr(
        notafiscal_postgres,
        "criar_objeto_json",
        lambda _arquivo: '{"chaveacesso":"123","numero":"73"}',
    )
    monkeypatch.setattr(notafiscal_postgres, "inserir_objeto_json", lambda *_args: None)
    monkeypatch.setattr(notafiscal_postgres, "connect", conectar)

    notafiscal_postgres.main()

    conectar.assert_called_once_with(database_url)
