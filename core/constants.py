"""
    criar uma constante com os valores de campos padrão conforme dados abaixo:
    field_values = tuple[str, str]
        field_values.append(("Valor do Serviço", "VALOR_SERVICO"))
        field_values.append(("Desconto incondicionado", "DESCONTO_INCONDICIONADO_VAL"))
        field_values.append(("Total Deduções/Reduções", "TOTAL_DEDUCOES_REDUCOES_VAL"))
        field_values.append(("Total Benefício Municipal", "TOTAL_BENEFICIO_MUNICIPAL_VAL"))
        field_values.append(("Base de Cálculo", "BASE_CALCULO_VAL"))
        field_values.append(("Alíquota", "ALIQUOTA_VAL"))
        field_values.append(("Valor do ISSQN", "VALOR_ISSQN_VAL"))
        field_values.append(("Base de cálculo para IBS/CBS", "BASE_CALCULO_IBS_CBS_VAL"))
        field_values.append(("Valores de Reemb./Repasse/Ressarc.", "VALORES_REEMB_REPASSE_RESSARC_VAL"))
        field_values.append(("Alíquota CBS", "ALIQUOTA_CBS_VAL"))
        field_values.append(("Redução Alíquota CBS", "REDUCAO_ALIQUOTA_CBS_VAL"))
        field_values.append(("Alíquota Efetiva CBS", "ALIQUOTA_EFETIVA_CBS_VAL"))
        field_values.append(("Valor CBS Total", "CBS_TOTAL_VAL"))
        field_values.append(("Alíquota IBS Estadual", "ALIQUOTA_IBS_ESTADUAL_VAL"))
        field_values.append(("Redução Alíquota IBS Estadual", "REDUCAO_ALIQUOTA_IBS_ESTADUAL_VAL"))
        field_values.append(("Alíquota Efetiva IBS Estadual", "ALIQUOTA_EFETIVA_IBS_ESTADUAL_VAL"))
        field_values.append(("Valor IBS Estadual", "VALOR_IBS_ESTADUAL_VAL"))
        field_values.append(("Alíquota IBS Municipal", "ALIQUOTA_IBS_MUNICIPAL_VAL"))
        field_values.append(("Redução Alíquota IBS Municipal", "REDUCAO_ALIQUOTA_IBS_MUNICIPAL_VAL"))
        field_values.append(("Alíquota Efetiva IBS Municipal", "ALIQUOTA_EFETIVA_IBS_MUNICIPAL_VAL"))
        field_values.append(("Valor IBS Municipal", "VALOR_IBS_MUNICIPAL_VAL"))
        field_values.append(("Valor IBS Total", "VALOR_IBS_TOTAL_VAL"))
        field_values.append(("Base de cálculo PIS/COFINS", "BASE_CALCULO_PIS_COFINS_VAL"))
        field_values.append(("PIS - Alíquota", "PIS_ALIQUOTA_VAL"))
        field_values.append(("PIS - Débito Apuração Própria", "PIS_DEBITO_VAL"))
        field_values.append(("COFINS - Alíquota", "COFINS_ALIQUOTA_VAL"))
        field_values.append(("COFINS - Débito Apuração Própria", "COFINS_DEBITO_VAL"))
        field_values.append(("IRPF", "IRPF_VAL"))
        field_values.append(("Contribuições Sociais - Retidas", "CONTRIB_SOCIAL_VAL"))
        field_values.append(("Contribuição Previdenciária - Retida", "CONTRIB_PREV_VAL"))
        field_values.append(("Valor percentual aproximado do total dos tributos da alíquota do Simples Nacional", "ALIQUOTA_SIMPLES_VAL"))
    corrigir a estrutura, se necessário.
"""
FIELD_VALUES: dict[str, str] = {
    "Valor do Serviço": "VALOR_SERVICO",
    "Desconto incondicionado": "DESCONTO_INCONDICIONADO_VAL",
    "Total Deduções/Reduções": "TOTAL_DEDUCOES_REDUCOES_VAL",
    "Total Benefício Municipal": "TOTAL_BENEFICIO_MUNICIPAL_VAL",
    "Base de Cálculo": "BASE_CALCULO_VAL",
    "Alíquota": "ALIQUOTA_VAL",
    "Valor do ISSQN": "VALOR_ISSQN_VAL",
    "Base de cálculo para IBS/CBS": "BASE_CALCULO_IBS_CBS_VAL",
    "Valores de Reemb./Repasse/Ressarc.": "VALORES_REEMB_REPASSE_RESSARC_VAL",
    "Alíquota CBS": "ALIQUOTA_CBS_VAL",
    "Redução Alíquota CBS": "REDUCAO_ALIQUOTA_CBS_VAL",
    "Alíquota Efetiva CBS": "ALIQUOTA_EFETIVA_CBS_VAL",
    "Valor CBS Total": "CBS_TOTAL_VAL",
    "Alíquota IBS Estadual": "ALIQUOTA_IBS_ESTADUAL_VAL",
    "Redução Alíquota IBS Estadual": "REDUCAO_ALIQUOTA_IBS_ESTADUAL_VAL",
    "Alíquota Efetiva IBS Estadual": "ALIQUOTA_EFETIVA_IBS_ESTADUAL_VAL",
    "Valor IBS Estadual": "VALOR_IBS_ESTADUAL_VAL",
    "Alíquota IBS Municipal": "ALIQUOTA_IBS_MUNICIPAL_VAL",
    "Redução Alíquota IBS Municipal": "REDUCAO_ALIQUOTA_IBS_MUNICIPAL_VAL",
    "Alíquota Efetiva IBS Municipal": "ALIQUOTA_EFETIVA_IBS_MUNICIPAL_VAL",
    "Valor IBS Municipal": "VALOR_IBS_MUNICIPAL_VAL",
    "Valor IBS Total": "VALOR_IBS_TOTAL_VAL",
    "Base de cálculo PIS/COFINS": "BASE_CALCULO_PIS_COFINS_VAL",
    "PIS - Alíquota": "PIS_ALIQUOTA_VAL",
    "PIS - Débito Apuração Própria": "PIS_DEBITO_VAL",
    "COFINS - Alíquota": "COFINS_ALIQUOTA_VAL",
    "COFINS - Débito Apuração Própria": "COFINS_DEBITO_VAL",
    "IRPF": "IRPF_VAL",
    "Contribuições Sociais - Retidas": "CONTRIB_SOCIAL_VAL",
    "Contribuição Previdenciária - Retida": "CONTRIB_PREV_VAL",
    "Valor percentual aproximado do total dos tributos da alíquota do Simples Nacional": "ALIQUOTA_SIMPLES_VAL",
}