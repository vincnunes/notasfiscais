import logging
import re
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import unquote, urlsplit

from bs4 import BeautifulSoup
from bs4.element import Tag

from core.utils.certificado import GerenciadorCertificadoA1
from core.cliente_http import ClienteHttp
import core.utils.utils as utils
import core.utils.html_utils as html_utils
from core.utils.constants import (
    FIELD_VALUES,
    FIELDS_EMITENTE,
    FIELDS_TOMADOR,
    HTML_HEAD,
    HTML_HEAD_VIEW,
    buscar_codigo_ibge_por_nome,
    get_tributation_codes,
)

logger = logging.getLogger(__name__)


class EndpointsNfse:
    """Enumeração das rotas da API do Emissor Nacional de NFS-e."""
    BASE_URL = "https://www.nfse.gov.br"
    ADN_BASE_URL = BASE_URL.replace('www', 'adn')
    LOGIN = f"{BASE_URL}/EmissorNacional/Login"
    DASHBOARD = f"{BASE_URL}/EmissorNacional/Dashboard"
    LOGIN_CERTIFICADO = f"{BASE_URL.replace('www', 'certificado')}/EmissorNacional/Certificado"
    EMISSAO_DPS = f"{BASE_URL}/EmissorNacional/DPS/Pessoas"
    NOTAS_EMITIDAS = f"{BASE_URL}/EmissorNacional/Notas/Emitidas"
    NOTAS_RECEBIDAS = f"{BASE_URL}/EmissorNacional/Notas/Recebidas"

class FalhaAutenticacaoError(Exception):
    """Exceção levantada quando as credenciais ou certificado são inválidos."""
    pass


class ClienteNfseNacional:
    """
    Cliente para integração com o portal do Emissor Nacional de NFS-e.
    Utiliza composição com o ClienteHttp para realizar as requisições.
    """


    def __init__(self,
                 usuario: Optional[str] = None,
                 senha: Optional[str] = None,
                 caminho_pfx: Optional[str] = None,
                 senha_pfx: Optional[str] = None,
                 save_path: Optional[str] = None,
                 path_structure: Optional[str] = None,
                 razao_social: Optional[str] = None,
                 cnpj_usuario: Optional[str] = None) -> None:
        """
        Inicializa o cliente da NFS-e.

        Args:
            usuario (str, opcional): CNPJ/CPF de acesso.
            senha (str, opcional): Senha do portal.
            caminho_pfx (str, opcional): Caminho absoluto ou relativo do arquivo .pfx.
            senha_pfx (str, opcional): Senha do arquivo .pfx.
            save_path (str, opcional): Caminho base para salvar arquivos.
            path_structure (str, opcional): Estrutura de pastas (ex: {ANO}/{MES}).
            razao_social (str, opcional): Nome do cliente para a tag {CLIENTE}.
        """
        self.http = ClienteHttp()
        self.usuario = usuario
        self.senha = senha
        self.caminho_pfx = caminho_pfx
        self.senha_pfx = senha_pfx
        self.save_path = save_path or "downloads"
        self.path_structure = path_structure or "{CLIENTE}/{TIPO}/{ANO}/{MES}"
        self.razao_social = razao_social
        self._token_csrf: Optional[str] = None
        self._tipo_consulta: Optional[str] = None
        self._cnpj_usuario: Optional[str] = cnpj_usuario or usuario or None

    
    def obter_cnpj(self) -> Optional[str]:
        """Retorna o CNPJ do usuário, se disponível."""
        return utils.obter_cnpj(self.usuario, self._cnpj_usuario)


    def _preparar_diretorios(self) -> None:
        """Cria diretórios base legados.
        Os downloads usam `save_path` e `path_structure` configurados.
        """
        Path("downloads/xmls").mkdir(parents=True, exist_ok=True)
        Path("downloads/pdfs").mkdir(parents=True, exist_ok=True)
        Path("downloads/htmls").mkdir(parents=True, exist_ok=True)


    def reconciliar_status_download(self, chave: str, status: Any) -> list[Path]:
        """Remove arquivos antigos em ``gerada`` quando a nota muda de status."""
        status_normalizado = utils.normalizar_status_nota(status)
        if status_normalizado not in {"cancelada", "substituida"}:
            return []

        chave_arquivo = Path(chave).name
        if not chave_arquivo or not Path(self.save_path).is_dir():
            return []

        removidos = []
        for arquivo in Path(self.save_path).rglob("*"):
            if not arquivo.is_file() or arquivo.stem != chave_arquivo:
                continue
            try:
                caminho_relativo = arquivo.relative_to(self.save_path)
            except ValueError:
                continue
            if "gerada" not in caminho_relativo.parts[:-1]:
                continue
            arquivo.unlink()
            removidos.append(arquivo)
            logger.info("Arquivo da nota removido após mudança de status: %s", arquivo)

        return removidos


    def _obter_token_verificacao(self) -> None:
        """Realiza requisição na página de login para extrair o RequestVerificationToken."""
        resposta = self.http.enviar_requisicao("GET", EndpointsNfse.LOGIN, verify=False)
        soup = BeautifulSoup(resposta.content, "html.parser")

        tag_form = soup.find("form")
        if tag_form:
            input_token = tag_form.find("input", {"name": "__RequestVerificationToken"})
            token_valor = input_token.get("value") if input_token else None
            if token_valor:
                self._token_csrf = str(token_valor)
                return
        else:
            raise ValueError("Não foi possível localizar o token CSRF na página de login.")

        raise ValueError("Não foi possível localizar o token CSRF na página de login.")


    def esta_autenticado(self) -> bool:
        """Verifica se a sessão atual possui acesso ao Dashboard e extrai o CNPJ."""
        resposta = self.http.enviar_requisicao("GET", EndpointsNfse.DASHBOARD)
        soup = BeautifulSoup(resposta.content, "html.parser")

        menu_perfil = soup.find('li', class_='dropdown perfil')
        if menu_perfil:
            perfil = menu_perfil.find("li")
            if perfil:
                perfil_text = perfil.text.strip()
                logger.info(f"Usuário logado: {perfil_text}")

                # Extrai o CNPJ/CPF do texto do perfil (geralmente no início
                # ou entre parênteses). Ex.: "19495981000113"
                cnpj = soup.find("span", class_="inscricao")
                if cnpj:
                    perfil_text = cnpj.text.strip()
                match = re.search(r'\d{11,14}', perfil_text)
                if match:
                    self._cnpj_usuario = match.group()
                    logger.info(f"CNPJ extraído: {self._cnpj_usuario}")

                return True
        return False


    def autenticar(self, usar_certificado: bool = True) -> bool:
        """
        Realiza a autenticação no portal via Certificado Digital ou Usuário/Senha.
        
        Returns:
            bool: True se a autenticação foi bem sucedida.
            
        Raises:
            FalhaAutenticacaoError: Se as credenciais estiverem ausentes ou inválidas.
        """
        self._obter_token_verificacao()
        headers_auth = {
            "origin": EndpointsNfse.BASE_URL,
            "referer": EndpointsNfse.LOGIN
        }

        # Lógica refatorada: O context manager fica encapsulado aqui!
        if usar_certificado and self.caminho_pfx and self.senha_pfx:
            logger.info("Autenticando via Certificado Digital...")

            # Os arquivos .pem são criados, usados no GET e imediatamente apagados do disco
            with GerenciadorCertificadoA1(self.caminho_pfx, self.senha_pfx) as cert_pem:
                self.http.enviar_requisicao(
                    "GET",
                    EndpointsNfse.LOGIN_CERTIFICADO,
                    cert=cert_pem,
                    headers=headers_auth
                )

            # Verifica se o cookie de sessão recebido é válido
            if not self.esta_autenticado():
                raise FalhaAutenticacaoError("Falha na autenticação por Certificado.")
            return True

        # Fallback para usuário e senha mantido
        if not self.usuario or not self.senha:
            raise FalhaAutenticacaoError("Credenciais não fornecidas para autenticação.")

        logger.info("Autenticando via Usuário e Senha...")
        payload = {
            "Inscricao": self.usuario,
            "Senha": self.senha,
            "__RequestVerificationToken": self._token_csrf
        }

        self.http.enviar_requisicao("POST", EndpointsNfse.LOGIN, data=payload, headers=headers_auth)

        if not self.esta_autenticado():
            raise FalhaAutenticacaoError("Falha na autenticação: Usuário ou senha incorretos.")
        return True


    def emitir_nota_simples(self, payload_dados: Dict[str, Any]) -> None:
        """
        Envia os dados de uma Declaração de Prestação de Serviço (DPS) para emitir NFS-e.
        Nota: Este método foi refatorado para receber um dicionário dinâmico.
        
        Args:
            payload_dados (Dict[str, Any]): Dicionário com os dados da nota.
        """
        self.http.enviar_requisicao(
            "POST",
            EndpointsNfse.EMISSAO_DPS,
            data=payload_dados
        )


    def _requisicao_adn(self, metodo: str, url: str, **kwargs: Any) -> Any:
        """Envia requisição usando certificado digital para o ADN."""
        if not self.caminho_pfx or not self.senha_pfx:
            raise ValueError("Certificado digital não configurado.")

        import time

        import requests

        with GerenciadorCertificadoA1(self.caminho_pfx, self.senha_pfx) as cert_pem:
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                )
            }
            if "headers" in kwargs:
                headers.update(kwargs.pop("headers"))

            tentativas = 5
            backoff = 2
            for tentativa in range(tentativas):
                try:
                    resposta = requests.request(
                        metodo, url, cert=cert_pem, verify=True, headers=headers, **kwargs
                    )
                    if resposta.status_code == 429:
                        logger.warning(
                            f"Recebido status 429 (Too Many Requests). "
                            f"Aguardando {backoff}s para tentar novamente..."
                        )
                        time.sleep(backoff)
                        backoff *= 2
                        continue
                    resposta.raise_for_status()
                    time.sleep(0.5)  # Pequeno delay para evitar sobrecarga
                    return resposta
                except requests.exceptions.RequestException as e:
                    has_resp = hasattr(e, "response") and e.response is not None
                    if has_resp and e.response.status_code == 429:
                        logger.warning(
                            f"Recebido status 429. Aguardando {backoff}s "
                            "para tentar novamente..."
                        )
                        time.sleep(backoff)
                        backoff *= 2
                        continue
                    if tentativa == tentativas - 1:
                        raise e
                    time.sleep(1)


    def salvar_xml_adn(
        self,
        xml_bytes: bytes,
        chave: str,
        status: str = "gerada",
        data_emissao: Any = None,
    ) -> str:
        """Salva o XML obtido do ADN no local configurado e retorna o caminho."""
        self.reconciliar_status_download(chave, status)
        nome_arquivo = f"{chave}.xml"

        # Preparação das tags de tempo
        ano, mes, dia = "0000", "00", "00"
        if data_emissao:
            try:
                if isinstance(data_emissao, str):
                    from datetime import datetime
                    if "T" in data_emissao:
                        dt = datetime.fromisoformat(data_emissao.replace("Z", "+00:00"))
                    elif "/" in data_emissao:
                        dt = datetime.strptime(data_emissao, "%d/%m/%Y")
                    else:
                        dt = datetime.strptime(data_emissao, "%Y-%m-%d %H:%M:%S")
                    ano, mes, dia = dt.strftime("%Y"), dt.strftime("%m"), dt.strftime("%d")
                elif hasattr(data_emissao, "strftime"):
                    ano = data_emissao.strftime("%Y")
                    mes = data_emissao.strftime("%m")
                    dia = data_emissao.strftime("%d")
            except Exception:
                pass

        tags = {
            "{ANO}": ano,
            "{MES}": mes,
            "{DIA}": dia,
            "{CLIENTE}": self.razao_social or self._cnpj_usuario or "CLIENTE_DESCONHECIDO",
            "{CNPJ}": self._cnpj_usuario or "00000000000000",
            "{TIPO}": self._tipo_consulta or "outros",
            "{STATUS}": self._normalizar_status_nota(status) or "gerada",
            "{EXT}": "xmls"
        }

        estrutura = self.path_structure
        if "{TIPO}" not in estrutura:
            estrutura += "/{TIPO}"
        if "{STATUS}" not in estrutura:
            estrutura += "/{STATUS}"
        if "{EXT}" not in estrutura:
            estrutura += "/{EXT}"

        caminho_relativo = estrutura
        for tag, val in tags.items():
            caminho_relativo = caminho_relativo.replace(tag, val)

        caminho_final = Path(self.save_path)
        for part in [p for p in caminho_relativo.replace("\\", "/").split("/") if p.strip()]:
            caminho_final = caminho_final / part

        caminho_final.mkdir(parents=True, exist_ok=True)
        caminho_completo = caminho_final / nome_arquivo

        try:
            conteudo_xml = re.sub(r">\s+<", "><", xml_bytes.decode("utf-8").strip())
            caminho_completo.write_text(conteudo_xml, encoding="utf-8")
            logger.info(f"XML da ADN salvo em: {caminho_completo}")
            return str(caminho_completo)
        except Exception as e:
            logger.error(f"Erro ao salvar XML da ADN: {e}")
            return ""


    def obter_impressao_html(self, chave: str) -> Optional[str]:
        """Recupera o HTML da página de impressão da nota a partir da chave de 44 dígitos."""
        try:
            visualizar_url = (
                f"{EndpointsNfse.BASE_URL}/EmissorNacional/Notas/Visualizar/Index/{chave}"
            )
            logger.info(
                f"Carregando visualizador para extrair link de impressão: {visualizar_url}"
            )
            resp = self.http.enviar_requisicao("GET", visualizar_url)
            soup = BeautifulSoup(resp.content, "html.parser")

            impressao_url = None
            for a in soup.find_all("a"):
                href = a.get("href") or ""
                if "Visualizar/Impressao" in href:
                    impressao_url = f"{EndpointsNfse.BASE_URL}{href}"
                    break

            if not impressao_url:
                logger.warning("Link de impressão não encontrado na página de visualização.")
                return None

            logger.info(f"Baixando HTML de impressão: {impressao_url}")
            resp_imp = self.http.enviar_requisicao("GET", impressao_url)
            return resp.text
        except Exception as e:
            logger.error(f"Erro ao obter HTML de impressão da nota {chave}: {e}")
            return None


    def _listar_notas_adn(
        self,
        tipo: str,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Busca notas no Ambiente de Distribuição Nacional (ADN) usando o certificado."""
        import base64
        import datetime
        import gzip
        import os
        import tempfile

        cnpj = utils.obter_cnpj(self)
        if not cnpj:
            return {"notas": [], "erro": "CNPJ não disponível."}

        self.define_tipo_consulta(tipo)

        dt_inicio = None
        dt_fim = None
        if data_inicio:
            try:
                dt_inicio = datetime.datetime.strptime(
                    data_inicio, "%d/%m/%Y"
                ).replace(hour=0, minute=0, second=0)
            except ValueError:
                pass
        if data_fim:
            try:
                dt_fim = datetime.datetime.strptime(
                    data_fim, "%d/%m/%Y"
                ).replace(hour=23, minute=59, second=59)
            except ValueError:
                pass

        nsu = 0
        dados_notas = []
        paginas = 0

        try:
            while paginas < 100:
                url = f"{EndpointsNfse.ADN_BASE_URL}/contribuintes/DFe/{nsu:020d}?cnpjConsulta={cnpj}"
                logger.info(f"Buscando lote DFe no ADN (NSU={nsu})...")
                try:
                    resp = self._requisicao_adn("GET", url)
                except Exception as ex:
                    import requests
                    has_resp = (
                        isinstance(ex, requests.exceptions.HTTPError)
                        and ex.response is not None
                    )
                    if has_resp and ex.response.status_code == 404:
                        logger.info("Fim da lista de documentos (ADN retornou 404).")
                        break
                    raise ex
                lote = resp.json().get("LoteDFe", [])
                if not lote:
                    break

                for doc in lote:
                    arquivo_xml_b64 = doc.get("ArquivoXml", "")
                    if not arquivo_xml_b64:
                        continue

                    try:
                        xml_bytes = gzip.decompress(base64.b64decode(arquivo_xml_b64))
                    except Exception as e:
                        logger.error(f"Erro ao descompactar XML do NSU {doc.get('NSU')}: {e}")
                        continue

                    # Parseia dados do XML temporariamente
                    from core.xml_parser import extrair_dados_nfse
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".xml") as temp_xml:
                        temp_xml.write(xml_bytes)
                        temp_xml_path = temp_xml.name

                    try:
                        dados_parsed = extrair_dados_nfse(temp_xml_path)
                    finally:
                        if os.path.exists(temp_xml_path):
                            os.remove(temp_xml_path)

                    if not dados_parsed:
                        continue

                    dt_emi = dados_parsed.get("data_emissao")
                    if dt_inicio and dt_emi and dt_emi < dt_inicio:
                        continue
                    if dt_fim and dt_emi and dt_emi > dt_fim:
                        continue

                    cnpj_prestador = dados_parsed.get("cnpj_prestador")
                    cnpj_tomador = dados_parsed.get("cnpj_tomador")

                    is_emitida = (cnpj_prestador == cnpj)
                    is_recebida = (cnpj_tomador == cnpj)

                    if tipo == "emitidas" and not is_emitida:
                        continue
                    if tipo == "recebidas" and not is_recebida:
                        continue

                    status_raw = str(dados_parsed.get("status_code", "100"))
                    if status_raw == "101":
                        status_limpo = "cancelada"
                    elif status_raw == "102":
                        status_limpo = "substituida"
                    else:
                        status_limpo = "gerada"

                    xml_path = self.salvar_xml_adn(
                        xml_bytes, dados_parsed["chave"], status_limpo, dt_emi
                    )

                    item_nota = {
                        "download_xml": (
                            f"{EndpointsNfse.ADN_BASE_URL}/xml/{dados_parsed['chave']}"
                        ),
                        "download_danfs-e": (
                            f"{EndpointsNfse.ADN_BASE_URL}/danfse/{dados_parsed['chave']}"
                        ),
                        "visualizar": (
                            f"{EndpointsNfse.BASE_URL}/EmissorNacional/Notas/"
                            f"Visualizar/Index/{dados_parsed['chave']}"
                        ),
                        "status_danfs-e": status_limpo,
                        "valor": f"R$ {dados_parsed.get('valor', 0.0):.2f}".replace(".", ","),
                        "data_emissao": dt_emi.strftime("%d/%m/%Y") if dt_emi else "",
                        "numero": dados_parsed.get("numero") or dados_parsed["chave"],
                        "xml_path_saved": xml_path
                    }
                    dados_notas.append(item_nota)

                max_nsu = max(doc["NSU"] for doc in lote)
                if max_nsu < nsu:
                    break
                nsu = max_nsu + 1
                paginas += 1

            return {"notas": dados_notas}
        except Exception as e:
            logger.error(f"Erro ao listar notas via ADN: {e}")
            return {"notas": [], "erro": f"Erro na consulta do ADN: {e}"}

    
    def listar_notas_emitidas(
        self,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
        pg: int = 1,
        usar_adn: bool = True,
    ) -> Dict[str, Any]:
        """
        Lista as notas fiscais emitidas em um período.
        """
        if usar_adn and self.caminho_pfx and self.senha_pfx:
            return self._listar_notas_adn("emitidas", data_inicio, data_fim)

        self.define_tipo_consulta("emitidas")
        params = {}
        if data_inicio and data_fim:
            params = {
                "busca": "",
                "datainicio": data_inicio,
                "datafim": data_fim,
                "pg": pg
            }

        self.http.sessao.headers.update({"Referer": EndpointsNfse.NOTAS_EMITIDAS})
        resposta = self.http.enviar_requisicao("GET", EndpointsNfse.NOTAS_EMITIDAS, params=params)
        soup = BeautifulSoup(resposta.content, "html.parser")
        manutencao = soup.find("h3", string=lambda s: s and "Esta funcionalidade encontra-se em manutenção" in s)
        if manutencao:
            return {"notas": [], "manutencao": "Esta funcionalidade encontra-se em manutenção"}
        
        corpo_tabela = soup.find("tbody")

        if not corpo_tabela:
            msg_erro_padrao = soup.find("span", {"class": "field-validation-error"})
            msg_sem_registro = soup.find("span", {"class": "sem-registros"})

            mensagem = "Erro desconhecido ao listar notas."
            if msg_erro_padrao:
                mensagem = msg_erro_padrao.get_text(strip=True)
            elif msg_sem_registro:
                mensagem = msg_sem_registro.get_text(strip=True)

            msg_txt = msg_sem_registro.get_text(strip=True) if msg_sem_registro else mensagem
            return {"notas": [], "erro": msg_txt}
        
        # encontrar a quantidade total de registros consultados através das divs com a classe "paginacao" > "descricao" e pegar o texto da div com a classe "descricao"
        total_registros = None
        paginacao = soup.find("div", {"class": "paginacao"})
        if paginacao:
            descricao = paginacao.find("div", {"class": "descricao"})
            if descricao:
                total_registros = descricao.get_text(strip=True)

        total_paginas = 1
        
        # Exibe a quantidade, em inteiro, do total de registros encontrados, removendo possíveis caracteres não numéricos.
        if total_registros:
            try:
                total_registros_int = int(re.sub(r'\D', '', total_registros))
                total_paginas = (total_registros_int + 14) // 15  # Arredonda para cima
                print(f"Total de registros encontrados: {total_registros_int}")
            except ValueError:
                print(f"Total de registros encontrados: {total_registros}")

        """
            Loop para percorrer todas as páginas e coletar os registros.
            A função de processamento de cada página deve ser chamada dentro deste loop.
        """
        dados_notas = []
        for pagina in range(1, total_paginas + 1):
            params["pg"] = pagina
            resposta_pg = self.http.enviar_requisicao("GET", EndpointsNfse.NOTAS_EMITIDAS, params=params)
            soup = BeautifulSoup(resposta_pg.content, "html.parser")
            corpo_tabela = soup.find("tbody")
            #resultado = self.testa_tabela(corpo_tabela, soup)
            linhas = corpo_tabela.find_all("tr") if corpo_tabela else []
            
            for linha in linhas:
                div_opcoes = linha.find("div", {"class": "list-group menu-content"})
                if not div_opcoes:
                    continue

                raw_status = linha.get("data-situacao", "unknown")
                status = raw_status if isinstance(raw_status, str) else str(raw_status)

                colunas = linha.find_all("td")
                data_emissao = ""
                numero = ""
                competencia = ""

                valor = linha.get("data-valor")
                if not valor:
                    col_valor = linha.find("td", {"class": "td-valor"})
                    if col_valor:
                        valor = col_valor.get_text(strip=True)
                if not valor:
                    valor = "0,00"

                for col in colunas:
                    txt = col.get_text(strip=True)
                    if re.match(r'\d{2}/\d{2}/\d{4}', txt):
                        data_emissao = txt
                    elif "R$" in txt:
                        valor = txt
                    elif txt.isdigit() and len(txt) < 15:
                        numero = txt
                    elif re.match(r'\d{2}/\d{4}', txt):
                        competencia = txt

                links = {}
                base = EndpointsNfse.BASE_URL
                for item in div_opcoes.find_all("a"):
                    key = item.get_text(strip=True).replace(" ", "_").lower()
                    links[key] = f"{base}{item['href']}"

                links.update({
                    "status_danfs-e": status.split("_")[-1].lower(),
                    "valor": valor,
                    "data_emissao": data_emissao,
                    "numero": numero,
                    "competencia": competencia
                })
                links.pop("cancelar_nfs-e", None)
                links.pop("substituir", None)

                dados_notas.append(links)

        return {"notas": dados_notas}


    def listar_notas_recebidas(
        self,
        data_inicio: Optional[str] = None,
        data_fim: Optional[str] = None,
        usar_adn: bool = True,
    ) -> Dict[str, Any]:
        """
        Lista as notas fiscais emitidas contra um cnpj em um determinado período.
        """
        if usar_adn and self.caminho_pfx and self.senha_pfx:
            return self._listar_notas_adn("recebidas", data_inicio, data_fim)

        self.define_tipo_consulta("recebidas")
        params = {}
        if data_inicio and data_fim:
            params = {
                "busca": "",
                "datainicio": data_inicio,
                "datafim": data_fim
            }

        self.http.sessao.headers.update({"Referer": EndpointsNfse.NOTAS_RECEBIDAS})
        resposta = self.http.enviar_requisicao("GET", EndpointsNfse.NOTAS_RECEBIDAS, params=params)
        soup = BeautifulSoup(resposta.content, "html.parser")
        corpo_tabela = soup.find("tbody")

        if not corpo_tabela:
            msg_erro_padrao = soup.find("span", {"class": "field-validation-error"})
            msg_sem_registro = soup.find("span", {"class": "sem-registros"})

            mensagem = "Erro desconhecido ao listar notas."
            if msg_erro_padrao:
                mensagem = msg_erro_padrao.get_text(strip=True)
            elif msg_sem_registro:
                mensagem = msg_sem_registro.get_text(strip=True)

            msg_txt = msg_sem_registro.get_text(strip=True) if msg_sem_registro else mensagem
            return {"notas": [], "erro": msg_txt}

        linhas = corpo_tabela.find_all("tr")
        dados_notas = []

        for linha in linhas:
            div_opcoes = linha.find("div", {"class": "list-group menu-content"})
            if not div_opcoes:
                continue

            raw_status = linha.get("data-situacao", "SITUACAO_GERADA")
            status = raw_status if isinstance(raw_status, str) else str(raw_status)

            colunas = linha.find_all("td")
            data_emissao = ""
            numero = ""

            valor = linha.get("data-valor")
            if not valor:
                col_valor = linha.find("td", {"class": "td-valor"})
                if col_valor:
                    valor = col_valor.get_text(strip=True)
            if not valor:
                valor = "0,00"

            for col in colunas:
                txt = col.get_text(strip=True)
                if re.match(r'\d{2}/\d{2}/\d{4}', txt):
                    data_emissao = txt
                elif "R$" in txt:
                    valor = txt
                elif txt.isdigit() and len(txt) < 15:
                    numero = txt

            links = {}
            base = EndpointsNfse.BASE_URL
            for item in div_opcoes.find_all("a"):
                key = item.get_text(strip=True).replace(" ", "_").lower()
                links[key] = f"{base}{item['href']}"
            links.pop("rejeitar", None)
            links.pop("confirmar", None)

            links.update({
                "status_danfs-e": status.split("_")[-1].lower(),
                "valor": valor,
                "data_emissao": data_emissao,
                "numero": numero
            })
            dados_notas.append(links)

        return {"notas": dados_notas}


    def define_tipo_consulta(self, tipo_consulta: str) -> None:
        """Define o tipo de consulta atual."""
        self._tipo_consulta = tipo_consulta


    def _baixar_arquivo(
        self,
        url: str,
        extensao: str,
        status: str = "",
        data_emissao: Any = None,
    ) -> str:
        """Baixa XML/PDF e grava em uma estrutura dinâmica por cliente, tipo, data,
        status e extensão.
        """
        chave = utils.extrair_chave_nota(url)
        self.reconciliar_status_download(chave, status)
        nome_arquivo = f"{chave}.{extensao}"

        # Preparação das tags de tempo
        ano, mes, dia = "0000", "00", "00"
        if data_emissao:
            try:
                if isinstance(data_emissao, str):
                    from datetime import datetime
                    if "T" in data_emissao:
                        dt = datetime.fromisoformat(data_emissao.replace("Z", "+00:00"))
                    elif "/" in data_emissao:
                        dt = datetime.strptime(data_emissao, "%d/%m/%Y")
                    else:
                        dt = datetime.strptime(data_emissao, "%Y-%m-%d %H:%M:%S")
                    ano, mes, dia = dt.strftime("%Y"), dt.strftime("%m"), dt.strftime("%d")
                elif hasattr(data_emissao, "strftime"):
                    ano = data_emissao.strftime("%Y")
                    mes = data_emissao.strftime("%m")
                    dia = data_emissao.strftime("%d")
            except ValueError:
                pass

        # Tags disponíveis
        tags = {
            "{ANO}": ano,
            "{MES}": mes,
            "{DIA}": dia,
            "{CLIENTE}": self.razao_social or self._cnpj_usuario or "CLIENTE_DESCONHECIDO",
            "{CNPJ}": self._cnpj_usuario or "00000000000000",
            "{TIPO}": self._tipo_consulta or "outros",
            "{STATUS}": utils.normalizar_status_nota(status) or "gerada",
            "{EXT}": f"{extensao}s"
        }

        estrutura = self.path_structure
        if "{TIPO}" not in estrutura:
            estrutura += "/{TIPO}"
        if "{STATUS}" not in estrutura:
            estrutura += "/{STATUS}"
        if "{EXT}" not in estrutura:
            estrutura += "/{EXT}"

        # Aplica as tags na estrutura
        caminho_relativo = estrutura
        for tag, val in tags.items():
            caminho_relativo = caminho_relativo.replace(tag, val)

        # Constrói o caminho final absoluto/relativo ao CWD usando Path do pathlib
        caminho_final = Path(self.save_path)
        for part in [p for p in caminho_relativo.replace("\\", "/").split("/") if p.strip()]:
            caminho_final = caminho_final / part

        caminho_final.mkdir(parents=True, exist_ok=True)
        caminho_completo = caminho_final / nome_arquivo

        try:
            if extensao.lower() == "xml":
                resposta = self.http.enviar_requisicao("GET", url)
                conteudo = resposta.text.strip()
                
                # Check dynamically if Captcha challenge was returned
                resposta_url = getattr(resposta, "url", "")
                if (
                    "ModalCaptcha" in resposta_url 
                    or "ModalCaptcha" in conteudo 
                    or conteudo.lower().startswith("<html") 
                    or conteudo.lower().startswith("<!doctype")
                    or not (conteudo.startswith("<") or conteudo.startswith("<?xml"))
                ):
                    logger.warning(
                        "Download de XML exige resolução de Captcha. "
                        "Retornando vazio."
                    )
                    return ""
                
                conteudo_xml = re.sub(r">\s+<", "><", conteudo)
                caminho_completo.write_text(conteudo_xml, encoding="utf-8")
            else:
                resposta = self.http.enviar_requisicao("GET", url, stream=True)
                
                # Check dynamically if Captcha challenge was returned
                resposta_url = getattr(resposta, "url", "")
                if "ModalCaptcha" in resposta_url:
                    raise RuntimeError("Download do PDF oficial exige Captcha.")
                
                conteudo_generator = resposta.iter_content(chunk_size=8192)
                try:
                    first_chunk = next(conteudo_generator)
                except StopIteration:
                    first_chunk = b""
                    
                if not first_chunk.startswith(b"%PDF"):
                    raise RuntimeError("Download do PDF oficial exige Captcha (HTML retornado).")
                
                with open(caminho_completo, "wb") as f:
                    f.write(first_chunk)
                    for chunk in conteudo_generator:
                        f.write(chunk)

            logger.info(f"Arquivo salvo em: {caminho_completo}")
            return str(caminho_completo)
        except Exception as e:
            if extensao.lower() == "pdf":
                chave_nota = chave
                logger.info(
                    f"Falha ao baixar PDF oficial ({e}). "
                    f"Recuperando HTML de impressão para chave (fallback): {chave_nota}"
                )
                html_content = self.obter_impressao_html(chave_nota)
                if html_content:
                    # Substituir todo o conteúdo da tag <head>, do html_content, pelo conteúdo da constante Configuracoes.HTML_HEAD
                    soup = BeautifulSoup(html_content, "html.parser")
                    head_tag = soup.head
                    if head_tag:
                        head_tag.clear()
                        head_tag.append(BeautifulSoup(HTML_HEAD_VIEW, "html.parser"))
                    # Substituir todos os atributos href="/EmissorNacional/" pelo caminho correto https://www.nfse.gov.br/EmissorNacional/login
                    for a_tag in soup.find_all("a", href=True):
                        if a_tag["href"].startswith("/EmissorNacional/"):
                            a_tag["href"] = f"https://www.nfse.gov.br{a_tag['href']}"
                    # Substituir todos os atributos src das imagens que tenham caminho relativo "/EmissorNacional/img/" pelo caminho correto "../../../../../img/" e manter o restante do caminho
                    for img_tag in soup.find_all("img", src=True):
                        if img_tag["src"].startswith("/EmissorNacional/img/"):
                            img_tag["src"] = f"../../../../../img/{img_tag['src'].split('/')[-1]}"
                    html_content = str(soup)
                    caminho_html = caminho_completo.with_suffix(".html")
                    caminho_html.write_text(html_content, encoding="utf-8")
                    logger.info(f"HTML de impressão salvo em: {caminho_html}")
                    return str(caminho_html)
            logger.error(f"Erro ao baixar {extensao}: {e}")
            return ""


    def baixar_html(self, url: str, status: str, data_emissao: Any = None, competencia: Any = None) -> str:
        """Baixa o XML de uma nota e salva no disco usando a estrutura configurada."""
        try:
            if self.caminho_pfx and self.senha_pfx:
                chave_nota = utils.extrair_chave_nota(url)
                self.reconciliar_status_download(chave_nota, status)
                nome_arquivo = f"{chave_nota}.html"
                
                # Preparação das tags de tempo
                ano, mes, dia = "0000", "00", "00"
                if data_emissao:
                    try:
                        if isinstance(data_emissao, str):
                            from datetime import datetime
                            if "T" in data_emissao:
                                dt = datetime.fromisoformat(data_emissao.replace("Z", "+00:00"))
                            elif "/" in data_emissao:
                                dt = datetime.strptime(data_emissao, "%d/%m/%Y")
                            else:
                                dt = datetime.strptime(data_emissao, "%Y-%m-%d %H:%M:%S")
                            ano, mes, dia = dt.strftime("%Y"), dt.strftime("%m"), dt.strftime("%d")
                        elif hasattr(data_emissao, "strftime"):
                            ano = data_emissao.strftime("%Y")
                            mes = data_emissao.strftime("%m")
                            dia = data_emissao.strftime("%d")
                    except ValueError:
                        pass

                # Tags disponíveis
                tags = {
                    "{ANO}": ano,
                    "{MES}": mes,
                    "{DIA}": dia,
                    "{CLIENTE}": self.razao_social or self._cnpj_usuario or "CLIENTE_DESCONHECIDO",
                    "{CNPJ}": self._cnpj_usuario or "00000000000000",
                    "{TIPO}": self._tipo_consulta or "outros",
                    "{STATUS}": utils.normalizar_status_nota(status) or "gerada",
                    "{EXT}": "htmls"
                }

                estrutura = self.path_structure
                if "{TIPO}" not in estrutura:
                    estrutura += "/{TIPO}"
                if "{STATUS}" not in estrutura:
                    estrutura += "/{STATUS}"
                if "{EXT}" not in estrutura:
                    estrutura += "/{EXT}"

                # Aplica as tags na estrutura
                caminho_relativo = estrutura
                for tag, val in tags.items():
                    caminho_relativo = caminho_relativo.replace(tag, val)

                # Constrói o caminho final absoluto/relativo ao CWD usando Path do pathlib
                caminho_final = Path(self.save_path)
                for part in [p for p in caminho_relativo.replace("\\", "/").split("/") if p.strip()]:
                    caminho_final = caminho_final / part

                caminho_final.mkdir(parents=True, exist_ok=True)
                caminho_completo = caminho_final / nome_arquivo

                # Verificar se o arquivo já existe
                #if caminho_completo.exists():
                if False:
                    print(f"Aviso: O arquivo {caminho_completo} já existe.")
                    return ""
                else:
                    html_content = self.obter_impressao_html(chave_nota)
                    if html_content:
                        # Substituir todo o conteúdo da tag <head>, do html_content, pelo conteúdo da constante Configuracoes.HTML_HEAD
                        soup = BeautifulSoup(html_content, "html.parser")
                        head_tag = soup.head
                        if head_tag:
                            head_tag.clear()
                            head_tag.append(BeautifulSoup(HTML_HEAD_VIEW, "html.parser"))
                        # Substituir todos os atributos href="/EmissorNacional/" pelo caminho correto https://www.nfse.gov.br/EmissorNacional/login
                        for a_tag in soup.find_all("a", href=True):
                            if a_tag["href"].startswith("/EmissorNacional/"):
                                a_tag["href"] = f"https://www.nfse.gov.br{a_tag['href']}"
                        # Substituir todos os atributos src das imagens que tenham caminho relativo "/EmissorNacional/img/" pelo caminho correto "../../../../../img/" e manter o restante do caminho
                        for img_tag in soup.find_all("img", src=True):
                            if img_tag["src"].startswith("/EmissorNacional/img/"):
                                img_tag["src"] = f"../../../../../img/{img_tag['src'].split('/')[-1]}"
                        
                        # Procurar pelos botões com a classe "btn btn-lg" e exibir seus IDs
                        botoes = soup.find_all("a", class_=lambda text: text and "btn btn-lg" in text)
                        for a_tag in botoes:
                            remove = ["btnNovaNFSe2","Voltar","btnDownloadXml","Imprimir","NFS-e Emitidas"]
                            botaonome = None
                            if "id" not in a_tag.attrs:
                                botaonome = a_tag.find_next("span").get_text(strip=True)
                            else:
                                botaonome = a_tag['id']

                            if botaonome in remove:
                                a_tag.decompose()
                            else:
                                titlebutton = None
                                class_button = "badge-pill valida"

                                if soup.find("h3", string=lambda text: (text and "Cancelamento" in text) and (text and "Substituição" in text)):
                                    titlebutton = "Substituída"
                                    class_button = "badge-pill substituida"
                                elif soup.find("h3", string=lambda text: (text and "Cancelamento" in text) and not (text and "Substituição" in text)):
                                    titlebutton = "Cancelada"
                                    class_button = "badge-pill cancelada"
                                else:
                                    titlebutton = "Válida"

                                ancester = a_tag.find_parent("li")
                                li_tag = soup.new_tag("li")
                                span_tag = soup.new_tag("span")
                                span_tag["class"] = class_button
                                span_tag.append(html_utils.get_image_button_class(soup, titlebutton))
                                li_tag.append(span_tag)
                                span_tag.string = titlebutton
                                ancester.append(li_tag)

                        identificacao_nfe = soup.find("h3", string="Informações da NFS-e")
                        if identificacao_nfe:
                            datageracao = utils.data_converter(identificacao_nfe.find_next("label", string="Data de geração").find_next("span", class_="form-control-static texto").get_text(strip=True))
                            identificacao_nfe.find_next("label", string="Data de geração").find_next("span", class_="form-control-static texto").string = datageracao
                            identificacao_nfe.find_next("label", string="Número").string = "Número da Nota"
                            html_utils.add_tag_codigo_descricao(
                                soup, "SITUACAO", identificacao_nfe.find_next("label", string="Situação"), identificacao_nfe.find_next("label", string="Situação")
                            )
                            html_utils.add_tag_codigo_descricao(
                                soup, "EMITENTE", identificacao_nfe.find_next("label", string="Emitente"), identificacao_nfe.find_next("label", string="Emitente")
                            )
                            html_utils.add_tag_codigo_descricao(
                                soup, "FINALIDADE", identificacao_nfe.find_next("label", string="Finalidade"), identificacao_nfe.find_next("label", string="Finalidade")
                            )
                            html_utils.add_tag_codigo_descricao(
                                soup, "AMBIENTE_GERADOR", identificacao_nfe.find_next("label", string="Ambiente Gerador"), identificacao_nfe.find_next("label", string="Ambiente Gerador")
                            )

                        identificacao_clm = soup.find("div", class_="pnlSujeito semi-aberto sujeito").find_next("h3", class_="panel-title") if soup.find("div", class_="pnlSujeito semi-aberto sujeito") else None               
                        if identificacao_clm is not None and "Cancelamento" in identificacao_clm.get_text(strip=True):
                            identificacao_clm.find_next("label", string="Data do Evento").find_next("span", class_="form-control-static texto").string = utils.data_converter(identificacao_clm.find_next("label", string="Data do Evento").find_next("span", class_="form-control-static texto").get_text(strip=True))
                            identificacao_clm.find_next("label", string="Data do registro do Evento").find_next("span", class_="form-control-static texto").string = utils.data_converter(identificacao_clm.find_next("label", string="Data do registro do Evento").find_next("span", class_="form-control-static texto").get_text(strip=True))
                            html_utils.add_tag_codigo_descricao(
                                soup, "JUSTIFICATIVA", identificacao_clm.find_next("label", string="Código da Justificativa"), identificacao_clm.find_next("label", string="Código da Justificativa")
                            )
                        
                        identificacao_dps = soup.find("h3", string="Informações da DPS")
                        dataemissao_label = None
                        if identificacao_dps:
                            identificacao_dps.find_next("label", string="Número").string = "Número da DPS"
                            identificacao_dps.find_next("label", string="Data de emissão").find_next("span", class_="form-control-static texto").string = utils.data_converter(identificacao_dps.find_next("label", string="Data de emissão").find_next("span", class_="form-control-static texto").get_text(strip=True))
                            serie_label = identificacao_dps.find_next("label", string="Série")
                            if serie_label:
                                html_utils.add_tag(
                                    soup, "Código de Verificação", chave_nota, serie_label
                                )

                            dataemissao_label = identificacao_dps.find_next("label", string="Data de emissão")
                            # pegar a tag span correspondente a tag label da data de emissão 
                            if dataemissao_label:
                                compet = competencia[3:7] + "-" + competencia[:2] + "-01 00:00:00-0300"
                                html_utils.add_tag(
                                    soup, "COMPETENCIA", compet, dataemissao_label
                                )
                            html_utils.add_hidden_tag(
                                soup, "NATUREZA_OPERACAO", "1", dataemissao_label
                            )
                            html_utils.add_hidden_tag(
                                soup, "OPTANTE_SIMPLES_NACIONAL", "1", dataemissao_label
                            )
                            html_utils.add_hidden_tag(
                                soup, "INCENTIVADOR_CULTURAL", "2", dataemissao_label
                            )
                            html_utils.add_hidden_tag(
                                soup, "VALOR_CREDITO", "0", dataemissao_label
                            )
                            html_utils.add_hidden_tag(
                                soup, "IND_DEST", "0", dataemissao_label
                            )
                            
                        identificacao_emitente = soup.find("h3", string="Prestador/Fornecedor")
                        for field, label_text in FIELDS_EMITENTE.items():
                            tag = identificacao_emitente.find_next("label", string=field)
                            if tag:
                                tag.string = label_text
                            if "Inscrição" in field:
                                tag.find_next("span", class_="form-control-static texto").string = "455319"
                            if "Regime" in field:
                                tag.find_next("span", class_="form-control-static texto").string = "6 - Sociedade de Profissionais"
                                html_utils.add_tag_codigo_descricao(
                                    soup, "REGIME_ESPECIAL_TRIBUTACAO", tag.get_text(strip=True), tag
                                )
                            
                            if "Endereço" in field:
                                endereco = identificacao_emitente.find_next("label", string="Endereço - EMITENTE").find_next("span", class_="form-control-static texto").get_text(strip=True)
                                endereco_dict = utils.separar_endereco(endereco, "EMITENTE")
                                for key, value in endereco_dict.items():
                                    html_utils.add_hidden_tag(
                                        soup, key, value, identificacao_emitente
                                    )

                        identificacao_tomador = soup.find("h3", string="Tomador/Adquirente")
                        if identificacao_tomador:
                            for field, label_text in FIELDS_TOMADOR.items():
                                tag = identificacao_tomador.find_next("label", string=lambda s: s in field)
                                tag2 = None
                                if tag:
                                    tag.string = label_text
                                    tag2 = identificacao_tomador.find_next("label", string=field + " - EMITENTE")
                                elif tag2 is not None:
                                    tag2.string = label_text
                                    
                                if "Endereço" in field:
                                    if tag:
                                        endereco = identificacao_tomador.find_next("label", string="Endereço - TOMADOR").find_next("span", class_="form-control-static texto").get_text(strip=True)
                                        endereco_dict = utils.separar_endereco(endereco, "TOMADOR")
                                        for key, value in endereco_dict.items():
                                            html_utils.add_hidden_tag(
                                                soup, key, value, identificacao_tomador
                                            )
                        else:
                            html_utils.add_endereco_tag(
                                soup, identificacao_emitente.find_previous("div", class_="panel panel-default panelExterno")
                            )

                        identificacao_tributomunicipal = soup.find("h3", string="ISSQN")
                        if identificacao_tributomunicipal:
                            tributavel_label = identificacao_tributomunicipal.find_next("label", string="Tributação do ISSQN")
                            html_utils.add_tag_codigo_descricao(
                                soup, "TRIBUTAVEL", tributavel_label.get_text(strip=True), tributavel_label
                            )
                            retencao_label = identificacao_tributomunicipal.find_next("label", string="Retenção")
                            html_utils.add_tag_codigo_descricao(
                                soup, "RETENCAO", retencao_label.get_text(strip=True), retencao_label
                            )


                        identificacao_srv = soup.find("h3", string="Serviço Prestado")
                        ctn = None
                        nbs = None
                        if identificacao_srv:
                            codigotributonacional_label = identificacao_srv.find_next("label", string="Código de Tributação Nacional")
                            html_utils.add_tag_codigo_descricao(
                                soup, "CTN", codigotributonacional_label.get_text(strip=True), codigotributonacional_label
                            )
                            ctn = codigotributonacional_label.find_next("span", class_="form-control-static texto").get_text(strip=True).split(" - ")[0]
                            
                            codigotributomunicipal_label = identificacao_srv.find_next("label", string="Código de Tributação Municipal")
                            html_utils.add_tag_codigo_descricao(
                                soup, "CTM", codigotributomunicipal_label.get_text(strip=True), codigotributomunicipal_label
                            )

                            item_nbs_label = identificacao_srv.find_next("label", string="Item da NBS correspondente ao serviço prestado")
                            html_utils.add_tag_codigo_descricao(
                                soup, "NBS", item_nbs_label.get_text(strip=True), item_nbs_label
                            )
                            nbs = item_nbs_label.find_next("span", class_="form-control-static texto").get_text(strip=True).split(" - ")[0]

                        identificacao_ibscbs = soup.find("h3", string="IBS/CBS")
                        if identificacao_ibscbs:
                            codigosituacaotributo_label = identificacao_ibscbs.find_next("label", string="Código de Situação Tributária")
                            html_utils.add_tag_codigo_descricao(
                                soup, "CST", codigosituacaotributo_label.get_text(strip=True), codigosituacaotributo_label
                            )

                            codigoclassiftributo_label = identificacao_ibscbs.find_next("label", string="Código de Classificação Tributária")
                            html_utils.add_tag_codigo_descricao(
                                soup, "CCT", codigoclassiftributo_label.get_text(strip=True), codigoclassiftributo_label
                            )

                            codigoindicoperacao = identificacao_ibscbs.find_next("label", string="Código indicador da operação")
                            html_utils.add_tag_codigo_descricao(
                                soup, "CIOP", codigoindicoperacao.get_text(strip=True), codigoindicoperacao
                            )

                            tipooperacao = identificacao_ibscbs.find_next("label", string="Tipo de Operação")
                            if tipooperacao:
                                html_utils.add_tag_codigo_descricao(
                                    soup, "TP", tipooperacao.get_text(strip=True), tipooperacao
                                )

                        identificacao_tributofederal = soup.find("h3", string="Outros Tributos")
                        if identificacao_tributofederal:
                            situacaopiscofins_label = identificacao_tributofederal.find_next("label", string="Situação tributária do PIS/COFINS")
                            html_utils.add_tag_codigo_descricao(
                                soup, "PIS", situacaopiscofins_label.get_text(strip=True), situacaopiscofins_label
                            )
                            descricaocontribuicoes_label = identificacao_tributofederal.find_next("label", string="Descrição Contribuições Sociais - Retidas")
                            html_utils.add_tag_codigo_descricao(
                                soup, "DESCRICAO_CONTRIBUICOES", descricaocontribuicoes_label.get_text(strip=True), descricaocontribuicoes_label
                            )

                        html_utils.convert_labels_to_hidden_tags(soup, FIELD_VALUES)

                        item_lista_servico = get_tributation_codes(ctn, nbs)
                        html_utils.add_hidden_tag(
                            soup, "ITEM_LISTA_SERVICO", item_lista_servico[0]["ITEM_LISTA_SERVICO"], dataemissao_label
                        )
                        html_utils.add_hidden_tag(
                            soup, "CODIGO_TRIBUTACAO_MUNICIPIO", item_lista_servico[0]["COD_TIBUTO_MUN_ISS"], dataemissao_label
                        )
                        html_utils.add_hidden_tag(
                            soup, "CODIGO_CNAE", item_lista_servico[0]["CNAE"], dataemissao_label
                        )
                        
                        """identificacao_versao = soup.find("div", _class="versao")
                        if identificacao_versao:"""
                            
                        html_content = str(soup)
                        caminho_html = caminho_completo.with_suffix(".html")
                        caminho_html.write_text(html_content, encoding="utf-8")
                        logger.info(f"HTML de impressão salvo em: {caminho_html}")
                        return str(caminho_html)

        except Exception as e:
            logger.error(f"Erro ao baixar html: {e}")
            return ""


    def baixar_xml(self, url: str, status: str, data_emissao: Any = None) -> str:
        """Baixa o XML de uma nota e salva no disco usando a estrutura configurada."""
        if self.caminho_pfx and self.senha_pfx:
            chave = url.split("/")[-1]
            logger.info(f"Recuperando XML via ADN para chave: {chave}")

            cnpj = utils.obter_cnpj(self)
            nsu = 0
            paginas = 0
            while paginas < 5:
                adn_url = f"{EndpointsNfse.ADN_BASE_URL}/contribuintes/DFe/{nsu:020d}?cnpjConsulta={cnpj}"
                try:
                    resp = self._requisicao_adn("GET", adn_url)
                except Exception as ex:
                    import requests
                    has_resp = (
                        isinstance(ex, requests.exceptions.HTTPError)
                        and ex.response is not None
                    )
                    if has_resp and ex.response.status_code == 404:
                        logger.info("Fim da lista de documentos (ADN retornou 404).")
                        break
                    raise ex
                lote = resp.json().get("LoteDFe", [])
                if not lote:
                    break

                for doc in lote:
                    if doc.get("ChaveAcesso") == chave:
                        import base64
                        import gzip
                        xml_bytes = gzip.decompress(base64.b64decode(doc["ArquivoXml"]))
                        return self.salvar_xml_adn(xml_bytes, chave, status, data_emissao)

                max_nsu = max(doc["NSU"] for doc in lote)
                nsu = max_nsu + 1
                paginas += 1

            logger.warning(f"Chave {chave} não encontrada no ADN.")

        return self._baixar_arquivo(url, "xml", status, data_emissao)


    def baixar_pdf(self, url: str, status: str, data_emissao: Any = None) -> str:
        """Baixa o PDF de uma nota e salva no disco usando a estrutura configurada."""
        chave = utils.extrair_chave_nota(url)
        self.reconciliar_status_download(chave, status)
        nome_arquivo = f"{chave}.pdf"

        ano, mes, dia = "0000", "00", "00"
        if data_emissao:
            try:
                if isinstance(data_emissao, str):
                    from datetime import datetime
                    if "T" in data_emissao:
                        dt = datetime.fromisoformat(data_emissao.replace("Z", "+00:00"))
                    elif "/" in data_emissao:
                        dt = datetime.strptime(data_emissao, "%d/%m/%Y")
                    else:
                        dt = datetime.strptime(data_emissao, "%Y-%m-%d %H:%M:%S")
                    ano, mes, dia = dt.strftime("%Y"), dt.strftime("%m"), dt.strftime("%d")
                elif hasattr(data_emissao, "strftime"):
                    ano = data_emissao.strftime("%Y")
                    mes = data_emissao.strftime("%m")
                    dia = data_emissao.strftime("%d")
            except Exception:
                pass

        tags = {
            "{ANO}": ano,
            "{MES}": mes,
            "{DIA}": dia,
            "{CLIENTE}": self.razao_social or self._cnpj_usuario or "CLIENTE_DESCONHECIDO",
            "{CNPJ}": self._cnpj_usuario or "00000000000000",
            "{TIPO}": self._tipo_consulta or "outros",
            "{STATUS}": utils.normalizar_status_nota(status) or "gerada",
            "{EXT}": "pdfs"
        }

        estrutura = self.path_structure
        if "{TIPO}" not in estrutura:
            estrutura += "/{TIPO}"
        if "{STATUS}" not in estrutura:
            estrutura += "/{STATUS}"
        if "{EXT}" not in estrutura:
            estrutura += "/{EXT}"

        caminho_relativo = estrutura
        for tag, val in tags.items():
            caminho_relativo = caminho_relativo.replace(tag, val)

        caminho_final = Path(self.save_path)
        for part in [p for p in caminho_relativo.replace("\\", "/").split("/") if p.strip()]:
            caminho_final = caminho_final / part

        caminho_final.mkdir(parents=True, exist_ok=True)
        caminho_completo = caminho_final / nome_arquivo

        # Se tiver certificado, tenta ADN
        if self.caminho_pfx and self.senha_pfx:
            adn_pdf_url = f"{EndpointsNfse.ADN_BASE_URL}/danfse/{chave}"
            logger.info(f"Baixando PDF via ADN: {adn_pdf_url}")
            try:
                resposta = self._requisicao_adn("GET", adn_pdf_url, stream=True)
                with open(caminho_completo, "wb") as f:
                    for chunk in resposta.iter_content(chunk_size=8192):
                        f.write(chunk)
                logger.info(f"PDF da ADN salvo em: {caminho_completo}")
                return str(caminho_completo)
            except Exception as e:
                logger.error(f"Erro ao baixar PDF da ADN: {e}")
                pass

        # Baixa arquivo normal (via portal)
        resultado_download = self._baixar_arquivo(url, "pdf", status, data_emissao)
        
        # Se falhou ou retornou HTML (ex: captcha) e temos o XML, gera offline!
        if not resultado_download or resultado_download.lower().endswith(".html"):
            # Calcula caminho do XML correspondente
            xml_tags = dict(tags)
            xml_tags["{EXT}"] = "xmls"
            xml_rel = estrutura
            for tag, val in xml_tags.items():
                xml_rel = xml_rel.replace(tag, val)
            
            caminho_xml_dir = Path(self.save_path)
            for part in [p for p in xml_rel.replace("\\", "/").split("/") if p.strip()]:
                caminho_xml_dir = caminho_xml_dir / part
            
            caminho_xml = caminho_xml_dir / f"{chave}.xml"
            if caminho_xml.exists():
                logger.info(
                    f"Download do PDF oficial falhou ou foi bloqueado. "
                    f"Gerando PDF offline a partir do XML local: {caminho_xml}"
                )
                from core.danfse_generator import DanfseGenerator
                try:
                    generator = DanfseGenerator(str(caminho_xml), status=status)
                    generator.gerar_pdf(str(caminho_completo))
                    logger.info(f"PDF gerado offline com sucesso em: {caminho_completo}")
                    return str(caminho_completo)
                except Exception as ex:
                    logger.error(f"Erro ao gerar PDF offline: {ex}")
        
        return resultado_download
