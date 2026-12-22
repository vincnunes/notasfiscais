"""Criptografia de variáveis sensíveis armazenadas no arquivo .env."""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Iterable
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from dotenv import dotenv_values, load_dotenv, set_key

if __package__:
    from core.utils.constants import RAIZ_PROJETO
else:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from utils.constants import RAIZ_PROJETO

PREFIXO_CRIPTOGRAFADO = "enc:"
VARIAVEL_CHAVE = "NFSE_ENCRYPTION_KEY"
ARQUIVO_ENV_PADRAO = RAIZ_PROJETO / ".env"
ARQUIVO_CHAVE_PADRAO = Path.home() / ".config" / "emissor_nfse" / ".env.key"
VARIAVEIS_SENSIVEIS_PADRAO = ("NFSE_SENHA", "DATABASE_URL_SERVER", "DATABASE_URL_LOCAL")


def _fernet(chave: str | bytes) -> Fernet:
    chave_bytes = chave.encode("utf-8") if isinstance(chave, str) else chave
    try:
        return Fernet(chave_bytes.strip())
    except ValueError as exc:
        raise ValueError(f"{VARIAVEL_CHAVE} não contém uma chave Fernet válida") from exc


def carregar_ou_criar_chave(
    caminho: str | Path = ARQUIVO_CHAVE_PADRAO,
    *,
    criar: bool = False,
) -> bytes:
    """Obtém a chave do ambiente ou do arquivo local, criando-a quando solicitado."""
    chave_ambiente = os.environ.get(VARIAVEL_CHAVE)
    if chave_ambiente:
        _fernet(chave_ambiente)
        return chave_ambiente.strip().encode("utf-8")

    arquivo = Path(caminho)
    if arquivo.is_file():
        chave = arquivo.read_bytes().strip()
        _fernet(chave)
        return chave

    if not criar:
        raise RuntimeError(
            f"Chave de criptografia não encontrada. Configure {VARIAVEL_CHAVE} "
            f"ou execute o módulo de criptografia para criar {arquivo}."
        )

    chave = Fernet.generate_key()
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.touch(mode=0o600, exist_ok=True)
    arquivo.chmod(0o600)
    arquivo.write_bytes(chave + b"\n")
    return chave


def criptografar_valor(valor: str, chave: str | bytes) -> str:
    """Criptografa um texto, evitando cifrar novamente valores já protegidos."""
    if valor.startswith(PREFIXO_CRIPTOGRAFADO):
        return valor
    token = _fernet(chave).encrypt(valor.encode("utf-8"))
    return PREFIXO_CRIPTOGRAFADO + token.decode("ascii")


def descriptografar_valor(valor: str, chave: str | bytes) -> str:
    """Descriptografa um texto produzido por :func:`criptografar_valor`."""
    if not valor.startswith(PREFIXO_CRIPTOGRAFADO):
        raise ValueError(f"Valor não começa com o prefixo {PREFIXO_CRIPTOGRAFADO!r}")

    token = valor.removeprefix(PREFIXO_CRIPTOGRAFADO).encode("ascii")
    try:
        return _fernet(chave).decrypt(token).decode("utf-8")
    except (InvalidToken, UnicodeDecodeError, UnicodeEncodeError) as exc:
        raise ValueError("Não foi possível descriptografar o valor com a chave informada") from exc


def obter_variavel_protegida(
    nome: str,
    *,
    arquivo_env: str | Path = ARQUIVO_ENV_PADRAO,
    caminho_chave: str | Path = ARQUIVO_CHAVE_PADRAO,
    obrigatoria: bool = True,
) -> str | None:
    """Lê uma variável e descriptografa seu valor quando ele possui o prefixo."""
    load_dotenv(Path(arquivo_env))
    valor = os.environ.get(nome)
    if valor is None or valor == "":
        if obrigatoria:
            raise RuntimeError(f"Configure a variável de ambiente {nome}")
        return None

    if not valor.startswith(PREFIXO_CRIPTOGRAFADO):
        return valor

    chave = carregar_ou_criar_chave(caminho_chave)
    return descriptografar_valor(valor, chave)


def criptografar_arquivo_env(
    arquivo_env: str | Path = ARQUIVO_ENV_PADRAO,
    variaveis: Iterable[str] = VARIAVEIS_SENSIVEIS_PADRAO,
    caminho_chave: str | Path = ARQUIVO_CHAVE_PADRAO,
) -> tuple[str, ...]:
    """Criptografa as variáveis selecionadas no arquivo e retorna as alteradas."""
    arquivo = Path(arquivo_env)
    if not arquivo.is_file():
        raise FileNotFoundError(f"Arquivo .env não encontrado: {arquivo}")

    valores = dotenv_values(arquivo)
    chave = carregar_ou_criar_chave(caminho_chave, criar=True)
    alteradas: list[str] = []
    for nome in variaveis:
        valor = valores.get(nome)
        if not valor or valor.startswith(PREFIXO_CRIPTOGRAFADO):
            continue
        set_key(arquivo, nome, criptografar_valor(valor, chave), quote_mode="never")
        alteradas.append(nome)
    return tuple(alteradas)


def _main() -> None:
    parser = argparse.ArgumentParser(
        description="Criptografa valores sensíveis no arquivo .env."
    )
    parser.add_argument("--arquivo", type=Path, default=ARQUIVO_ENV_PADRAO)
    parser.add_argument("--chave", type=Path, default=ARQUIVO_CHAVE_PADRAO)
    parser.add_argument(
        "--variaveis",
        nargs="+",
        default=list(VARIAVEIS_SENSIVEIS_PADRAO),
        help="Nomes das variáveis a criptografar.",
    )
    args = parser.parse_args()


    print("Servidor:", obter_variavel_protegida("DATABASE_URL"))
    print("Local:", obter_variavel_protegida("DATABASE_URL_LOCAL"))
    

    alteradas = criptografar_arquivo_env(args.arquivo, args.variaveis, args.chave)
    if alteradas:
        print(f"Variáveis criptografadas: {', '.join(alteradas)}")
    else:
        print("Nenhuma variável foi alterada.")


if __name__ == "__main__":
    _main()
