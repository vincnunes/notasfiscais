"""
    Criar funcao para testar se a string contem estrutura de formatacao de CPF ou CNPJ para retornar verdadeiro ou falso.
    Não testar o tamanho da string, apenas a estrutura de formatação (###.###.###-## ou ##.###.###/####-##).
"""
def is_cpf_cnpj(string):
    import re
    cpf_pattern = r"^\d{3}\.\d{3}\.\d{3}-\d{2}$"
    cnpj_pattern = r"^\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}$"
    return bool(re.match(cpf_pattern, string) or re.match(cnpj_pattern, string))

"""
def is_cpf_cnpj(string):
    string = string.replace(".", "").replace("-", "").replace("/", "")
    if len(string) == 11:
        return True
    elif len(string) == 14:
        return True
    else:
        return False
"""

def main():
    nota = "23044002223674714000180000000000007326110762388170"
    print("ESTADO: ", nota[:2])
    print("CIDADE:", nota[:7])
    print("DESCONHECIDO: ", nota[7:9])
    print("CNPJ: ", nota[9:23])
    print("NOTA: ", nota[23:36])
    print("CODIGO: ", nota[36:40])
    print("ID: ", nota[40:50])
    print("NUMERO DA NOTA: ", int(nota[23:36]))
    print("CPF ou CNPJ: ", is_cpf_cnpj('23.674.714/0001-80'))
    print("CPF ou CNPJ: ", is_cpf_cnpj('123.456.789-09'))
    print("CPF ou CNPJ: ", is_cpf_cnpj('63540111'))
    print("CPF ou CNPJ: ", is_cpf_cnpj('23044002223674714000180000000000007326110762388170'))
    print("CPF ou CNPJ: ", is_cpf_cnpj('Vinicus Cpored Nunes'))

if __name__ == "__main__":
    main()