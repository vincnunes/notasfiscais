# Importação de HTMLs de NFS-e

Foram analisados HTMLs de visualização do Emissor Nacional com rótulos visíveis
e ocultos. O rótulo oculto contém o nome técnico de campos como
`Código SITUACAO`; seu `span` seguinte contém o valor correspondente. Pares
visíveis também são aceitos, inclusive quando o valor fica dentro de um
`div.input-group`.

`extrair_campos_html` devolve uma lista de objetos `{"secao": "...",
"label": "...", "valor": "..."}` na ordem do documento. Valores são strings,
inclusive números, datas, `-` e textos vazios; espaços e quebras de linha são
normalizados. A seção e a lista preservam rótulos repetidos. Símbolos de moeda
e porcentagem que aparecem em elementos separados não são acrescentados ao
valor. Campos ausentes não são criados. HTMLs sem estrutura ou sem valor de
um rótulo reconhecido geram erro, em vez de serem importados parcialmente.

## Mapeamento e armazenamento

`extrair_campos_tabela` usa `FIELDS_HTML` para relacionar a seção e o rótulo a
um `table_field`. `inserir_nota` cria o `INSERT` com as colunas encontradas
nesse mapeamento e mantém a lista original em `campos_html`. Identificadores
SQL são montados pelo `psycopg.sql`; os valores continuam parametrizados.
Os campos `chaveacesso` e `numero` são obrigatórios.

Para importar valores com os tipos definidos em `FIELDS_HTML`,
`extrair_dados_tipados` converte `integer` em `int`, `numeric` em `Decimal`,
`date`/`timestamp` em `date`/`datetime` e valores `-` ou vazios em `None`.
`criar_objeto_json` serializa esse resultado como um objeto cuja chave é o
`table_field`; decimais recebem sempre duas casas e datas mantêm o fuso
horário. `inserir_objeto_json` lê o JSON, valida as chaves contra
`FIELDS_HTML`, reconstrói os tipos Python e executa o `INSERT` parametrizado.
`atualizar_objeto_json` aplica a mesma validação e atualiza, pela
`chaveacesso`, somente as colunas presentes no JSON. Valores nulos substituem
os valores existentes; campos ausentes permanecem inalterados. Como na inserção,
`chaveacesso` e `numero` são obrigatórios e a transação pertence ao chamador.

Uma tabela compatível precisa incluir as colunas dos `table_field` recebidos,
além de `campos_html`. O documento original propunha:

| Coluna | Tipo | Conteúdo |
|---|---|---|
| `id` | `bigint` | Identificador interno |
| `chaveacesso` | `text`, único | Chave exibida na identificação da NFS-e |
| `numero` | `text` | Número da nota, distinto do número da DPS |
| `campos_html` | `jsonb` | Lista completa de seção, rótulo e valor textual |
| `criado_em` | `timestamptz` | Instante da inserção |

Para consultas financeiras estruturadas, sugere-se avaliar colunas adicionais:
`numero_dps` e `serie_dps` como `text`; `data_geracao` e `data_emissao_dps`
como `timestamptz`; CPF/CNPJ, nomes, situação e descrição do serviço como
`text`; `valor_servico`, base de cálculo, ISSQN, IBS, CBS e retenções como
`numeric(18,2)`; e alíquotas como `numeric` com escala adequada. É necessário
definir conversão, precisão e tratamento de valores ausentes antes de adicionar
essas colunas; os valores originais continuam disponíveis em `campos_html`.

Revise e adapte a tabela ao schema existente antes de usar a importação. O
código não cria nem altera tabelas. Campos ausentes em `FIELDS_HTML` não são
inseridos; o relatório `core/dados/fields_html_diferencas.csv` lista os rótulos
esperados que não existem no HTML e os rótulos encontrados que não existem na
constante, sem gravar seus valores fiscais.

## Uso

Instale um driver PostgreSQL DB-API opcional, por exemplo
`pip install 'psycopg[binary]>=3.2,<4'`. Prepare o banco a partir da proposta
revisada e configure `DATABASE_URL` no arquivo `.env`. Para proteger a URL,
execute `python -m core.criptografia_env`; a conexão é descriptografada em
memória e a chave fica em `~/.config/emissor_nfse/.env.key` ou em
`NFSE_ENCRYPTION_KEY`.
Em seguida:

```python
import psycopg

from core.criptografia_env import obter_variavel_protegida
from core.notafiscal_postgres import importar_htmls

diretorio = "/caminho/para/htmls"
with psycopg.connect(obter_variavel_protegida("DATABASE_URL")) as conexao:
    quantidade = importar_htmls(conexao, diretorio)
print(f"{quantidade} notas importadas")
```

Para processar uma nota pelo fluxo tipado:

```python
import psycopg

from core.criptografia_env import obter_variavel_protegida
from core.importacao_nfse import criar_objeto_json
from core.notafiscal_postgres import inserir_objeto_json

objeto = criar_objeto_json("/caminho/para/nota.html")
with psycopg.connect(obter_variavel_protegida("DATABASE_URL")) as conexao:
    inserir_objeto_json(conexao, objeto)
```

O arquivo também pode ser executado sem argumentos. Ele usa o primeiro item
de `HTMLS_PADRAO` e lê a conexão de `DATABASE_URL`:

```bash
python -m core.notafiscal_postgres
```

Também é possível executar diretamente:

```bash
python core/notafiscal_postgres.py
```

O contexto da conexão confirma a transação ao concluir ou faz rollback em
caso de erro; `importar_htmls` não faz commit nem rollback. Sem esse contexto,
o chamador deve gerenciar a transação. Erros de leitura, validação ou banco são
propagados. A importação não percorre subdiretórios e falha quando não encontra
arquivos `.html`. Uma duplicata rejeitada pelo banco interrompe o lote e, no
exemplo, desfaz toda a transação.

Os HTMLs e os campos extraídos podem conter dados fiscais e pessoais sensíveis.
Proteja os arquivos e o banco com controle de acesso e retenção apropriados.
O HTML completo não é armazenado: ele pode conter dados de sessão do portal.
