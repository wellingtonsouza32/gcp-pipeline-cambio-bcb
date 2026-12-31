import os
from datetime import datetime
from pathlib import Path
from google.cloud import bigquery

from extract import BUCKET_NAME, enviar_para_gcs, extrair_ptax
from load_bigquery import (
    PROJECT_ID,
    buscar_ultimo_json_gcs,
    carregar_no_bigquery,
    transformar_registros,
)


def atualizar_camada_gold() -> None:
    """Executa a query SQL da camada Gold no BigQuery."""
    caminho_sql = Path("sql/gold_cotacoes_metricas.sql")
    query = caminho_sql.read_text(encoding="utf-8")

    client = bigquery.Client(project=PROJECT_ID)
    print("Atualizando camada Gold no BigQuery...")
    job = client.query(query)
    job.result()
    print("Camada Gold atualizada com sucesso!")


def executar_pipeline() -> None:
    """Executa o pipeline completo: Bronze (GCS) -> Silver (BQ) -> Gold (BQ)."""
    hoje = datetime.now()

    # 1. Bronze: API -> JSON -> Cloud Storage
    arquivo = extrair_ptax(moeda="USD", dias=30)
    destino_gcs = f"bronze/ptax/ano={hoje.strftime('%Y')}/mes={hoje.strftime('%m')}/{arquivo.name}"
    enviar_para_gcs(arquivo, BUCKET_NAME, destino_gcs)

    # 2. Silver: Cloud Storage -> BigQuery (particionada)
    brutos = buscar_ultimo_json_gcs(BUCKET_NAME)
    tratados = transformar_registros(brutos, moeda="USD")
    carregar_no_bigquery(tratados)

    # 3. Gold: SQL analítico no BigQuery
    atualizar_camada_gold()


if __name__ == "__main__":
    executar_pipeline()