"""Constantes das regras de negócio (RN01 a RN12)."""

# RN01 - valores de crédito aceitos (em centavos) e teto do crédito acumulado.
VALORES_CREDITO_ACEITOS = frozenset({50, 100, 200, 500, 1000, 2000})
LIMITE_CREDITO = 5000

# Açúcar: de 0 a 3 porções de 5 g, sem custo.
GRAMAS_POR_PORCAO_ACUCAR = 5
MIN_PORCOES_ACUCAR = 0
MAX_PORCOES_ACUCAR = 3

# Cada bebida usa um copo.
COPOS_POR_BEBIDA = 1

# RN07 - preparos concluídos que exigem limpeza.
PREPAROS_ATE_LIMPEZA = 30
