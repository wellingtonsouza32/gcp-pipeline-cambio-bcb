CREATE OR REPLACE TABLE `pipeline-cambio-bcb.dw_cambio.gold_cotacoes_metricas`
PARTITION BY data_cotacao
AS
WITH fechamento_diario AS (
  -- Mantém apenas a última cotação (fechamento) de cada dia útil
  SELECT
    moeda,
    data_cotacao,
    data_hora_cotacao,
    cotacao_compra,
    cotacao_venda,
    tipo_boletim
  FROM `pipeline-cambio-bcb.dw_cambio.silver_cotacoes`
  QUALIFY ROW_NUMBER() OVER (
    PARTITION BY moeda, data_cotacao
    ORDER BY data_hora_cotacao DESC
  ) = 1
)
SELECT
  moeda,
  data_cotacao,
  cotacao_compra,
  cotacao_venda,
  ROUND(cotacao_venda - cotacao_compra, 4) AS spread_compra_venda,
  LAG(cotacao_venda) OVER (
    PARTITION BY moeda
    ORDER BY data_cotacao
  ) AS cotacao_venda_dia_anterior,
  ROUND(
    ((cotacao_venda - LAG(cotacao_venda) OVER (PARTITION BY moeda ORDER BY data_cotacao))
    / NULLIF(LAG(cotacao_venda) OVER (PARTITION BY moeda ORDER BY data_cotacao), 0)) * 100,
    4
  ) AS variacao_percentual_dia,
  ROUND(
    AVG(cotacao_venda) OVER (
      PARTITION BY moeda
      ORDER BY data_cotacao
      ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ),
    4
  ) AS media_movel_7d,
  CURRENT_TIMESTAMP() AS atualizado_em
FROM fechamento_diario
