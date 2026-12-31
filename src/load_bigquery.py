import json
import os
from datetime import datetime, timezone
from google.cloud import bigquery, storage

PROJECT_ID = os.getenv("GCP_PROJECT_ID", "pipeline-cambio-bcb")
BUCKET_NAME = os.getenv("GCS_BUCKET_NAME", "bcb-dados-wellington-2027")
DATASET_ID = "dw_cambio"
TABLE_ID = "silver_cotacoes"


def buscar_ultimo_json_gcs(bucket_name: str, prefixo: str = "bronze/ptax/") -> list[dict]:
    """Busca o arquivo JSON mais recente na camada bronze do Cloud Storage."""
    client = storage.Client()
    blobs = [b for b in client.list_blobs(bucket_name, prefix=prefixo) if b.name.endswith(".json")]
    if not blobs:
        raise FileNotFoundError(f"Nenhum JSON encontrado em gs://{bucket_name}/{prefixo}")

    ultimo_blob = max(blobs, key=lambda b: b.updated)
    print(f"Lendo arquivo do GCS: gs://{bucket_name}/{ultimo_blob.name}")
    conteudo = ultimo_blob.download_as_text(encoding="utf-8")
    return json.loads(conteudo)


def transformar_registros(registros_brutos: list[dict], moeda: str = "USD") -> list[dict]:
    """Padroniza nomes, tipos e adiciona metadados de carga (Camada Silver)."""
    agora_utc = datetime.now(timezone.utc).isoformat()
    registros_tratados = []

    for item in registros_brutos:
        data_hora = item.get("dataHoraCotacao")
        if not data_hora:
            continue

        registros_tratados.append(
            {
                "moeda": moeda,
                "cotacao_compra": float(item["cotacaoCompra"]),
                "cotacao_venda": float(item["cotacaoVenda"]),
                "data_hora_cotacao": data_hora,
                "data_cotacao": data_hora[:10],
                "tipo_boletim": item.get("tipoBoletim", ""),
                "data_carga": agora_utc,
            }
        )

    return registros_tratados


def carregar_no_bigquery(registros: list[dict]) -> None:
    """Carrega os registros tratados no BigQuery em tabela particionada por data."""
    client = bigquery.Client(project=PROJECT_ID)
    tabela_destino = f"{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}"

    schema = [
        bigquery.SchemaField("moeda", "STRING", mode="REQUIRED"),
        bigquery.SchemaField("cotacao_compra", "FLOAT64", mode="REQUIRED"),
        bigquery.SchemaField("cotacao_venda", "FLOAT64", mode="REQUIRED"),
        bigquery.SchemaField("data_hora_cotacao", "DATETIME", mode="REQUIRED"),
        bigquery.SchemaField("data_cotacao", "DATE", mode="REQUIRED"),
        bigquery.SchemaField("tipo_boletim", "STRING", mode="NULLABLE"),
        bigquery.SchemaField("data_carga", "TIMESTAMP", mode="REQUIRED"),
    ]

    job_config = bigquery.LoadJobConfig(
        schema=schema,
        write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        time_partitioning=bigquery.TimePartitioning(
            type_=bigquery.TimePartitioningType.DAY,
            field="data_cotacao",
        ),
    )

    job = client.load_table_from_json(registros, tabela_destino, job_config=job_config)
    job.result()  # Aguarda concluir

    tabela = client.get_table(tabela_destino)
    print(f"Carga concluída! {tabela.num_rows} linhas na tabela {tabela_destino}")


if __name__ == "__main__":
    brutos = buscar_ultimo_json_gcs(BUCKET_NAME)
    tratados = transformar_registros(brutos, moeda="USD")
    carregar_no_bigquery(tratados)