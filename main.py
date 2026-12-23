
"""Script de exemplo para autenticar no portal e baixar notas via `core`."""

import logging
import os

from dotenv import load_dotenv

import core.utils.utils as utils
from core.cliente_nfse import ClienteNfseNacional
from core.utils.criptografia_env import obter_variavel_protegida

# Carrega as variáveis de ambiente do arquivo .env
load_dotenv()

# Opcional: Configura um logger básico para o main
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


def main():
    username = os.getenv("NFSE_USUARIO")
    password = obter_variavel_protegida("NFSE_SENHA")

    cert_path = os.getenv("CERTIFICADO_PATH")
    cert_senha = obter_variavel_protegida("CERTIFICADO_SENHA", obrigatoria=False)

    if not cert_path or not cert_senha:
        logging.warning("Variáveis para certificado não encontradas; seguindo sem certificado.")

    # Instancia a classe passando APENAS o usuário (CNPJ/CPF) e a senha.
    cliente = ClienteNfseNacional(
        usuario=username,  # Apenas números, sem pontos ou traços
        senha=password,
        caminho_pfx=cert_path,
        senha_pfx=cert_senha
    )

    try:
        # O método autenticar vai pular a lógica de certificado
        # e realizar o POST no formulário de login padrão.
        print("Iniciando login...")
        cliente.autenticar(usar_certificado=False)

        # Exibe o CNPJ autenticado
        cnpj = utils.obter_cnpj(username) or "CNPJ_DESCONHECIDO"
        print(f"CNPJ autenticado: {cnpj}")
        print(f"Downloads serão salvos em: downloads/{cnpj}/")

        # A partir daqui, a sessão já está com os cookies corretos
        resultado = cliente.listar_notas_emitidas("01/12/2026", "31/12/2026", usar_adn=False)
        # resultado = cliente.listar_notas_recebidas("01/01/2026", "31/01/2026")

        if "erro" in resultado:
            print("Erro ao buscar notas:", resultado["erro"])
        elif "manutencao" in resultado:
            print("Aviso:", resultado["manutencao"])
        else:
            print(f"Foram encontradas {len(resultado['notas'])} notas emitidas.")
            for nota in resultado["notas"]:
                situacao = nota.get("status_danfs-e")
                data_emissao = nota.get("data_emissao")
                competencia = nota.get("competencia")
                if nota.get("download_danfs-e"):
                    caminho = cliente.baixar_html(nota["download_danfs-e"], situacao, data_emissao, competencia)
                    print(f"HTML Salvo em: {caminho}")
                """if nota.get("download_xml"):
                    caminho = cliente.baixar_xml(nota["download_xml"], situacao, data_emissao, competencia)
                    print(f"XML Salvo em: {caminho}")"""

    except Exception as e:
        # Captura nossa FalhaAutenticacaoError ou erros de rede do requests
        print(f"Ocorreu uma falha no processo: {e}")


if __name__ == "__main__":
    main()
