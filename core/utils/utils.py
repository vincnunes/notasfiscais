import unicodedata
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit
from typing import Any, Optional
from core.utils.constants import (
    buscar_codigo_ibge_por_nome
)

def extrair_chave_nota(url: str) -> str:
    """Extrai a chave de uma URL de download ou retorna o caminho local."""
    caminho = unquote(urlsplit(url).path)
    return Path(caminho).name


def normalizar_status_nota(status: Any) -> str:
    texto = str(status or "").strip().lower().replace("-", "_")
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return texto.rsplit("_", 1)[-1]


def obter_cnpj(usuario: Optional[str], cnpj_usuario: Optional[str] = None) -> Optional[str]:
    """Retorna o CNPJ/CPF autenticado, se disponível."""
    if cnpj_usuario:
        return cnpj_usuario

    if usuario:
        apenas_digitos = re.sub(r"\D", "", usuario)
        if len(apenas_digitos) in (11, 14):
            return apenas_digitos

    return None


def data_converter(
    data_emissao: Any
) -> str:
    # Converte a data de emissão para ano, mês, dia, horra completa e fuso horário ajustando a formatação da string recebida: "dd/mm/yyyy' \r\n            às\r\n            'HH:MM:SS-03:00" para formato utilizável pelo datetime
    ano, mes, dia, hora_completa, fuso = "0000", "00", "00", "00:00:00", "-03:00"
    if data_emissao:
        try:
            if isinstance(data_emissao, str):
                from datetime import datetime
                data_emissao = data_emissao.replace(" \r\n            às\r\n            ", " ").strip()
                if "T" in data_emissao:
                    dt = datetime.fromisoformat(data_emissao.replace("Z", "+00:00"))
                elif "/" in data_emissao:
                    dt = datetime.strptime(data_emissao, "%d/%m/%Y %H:%M:%S%z")
                ano, mes, dia = f"{dt.year:04d}", f"{dt.month:02d}", f"{dt.day:02d}"
                if hasattr(dt, "hour"):
                    hora_completa = f"{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d}"
                if hasattr(dt, "tzinfo") and dt.tzinfo:
                    fuso = dt.strftime("%z")
        except Exception as e:
            logger.error(f"Erro ao converter data de emissão: {e}")
    return ano + "-" + mes + "-" + dia + " " + hora_completa + fuso


"""
    Método separar dados do endereço em componentes como rua, número, bairro, cidade, estado e CEP.
"""
def separar_endereco(endereco: str, tipo: str) -> dict[str, str]:
    partes = endereco.split(",")
    logradouro = partes[0].strip()
    numero_complemento = partes[1].strip()
    if "/" in numero_complemento:
        numero, complemento = numero_complemento.split("/", 1)
    else:
        numero = numero_complemento
        complemento = ""
    bairro = ""
    cep = ""
    cidade = ""
    codigo_cidade = ""
    estado = ""
    for parte in partes[2:]:
        if parte.strip().startswith("Bairro"):
            bairro = parte.replace("Bairro", "").strip()
        elif parte.replace("\r\n", "").strip().startswith("CEP"):
            cep = parte.strip().replace("CEP", "").strip()
        elif "/" in parte:
            cidade, estado = parte.replace("\r\n", "").strip().split("/", 1)
            codigo_cidade = buscar_codigo_ibge_por_nome(cidade)
    return {
        "LOGRADOURO_" + tipo: logradouro,
        "NUMERO_" + tipo: numero,
        "COMPLEMENTO_" + tipo: complemento,
        "BAIRRO_" + tipo: bairro,
        "CIDADE_" + tipo: cidade,
        "CODIGO_CIDADE_" + tipo: codigo_cidade,
        "ESTADO_" + tipo: estado,
        "CEP_" + tipo: cep,
    }