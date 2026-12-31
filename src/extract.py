import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import requests
from google.cloud import storage

BUCKET_NAME = os.getenv("GCS_BUCKET_NAME", "bcb-dados-wellington-2027")


def extrair_ptax(moeda: str = "USD", dias: int = 30) -> Path:
    """Extrai cotações PTAX do Banco Central e salva em JSON local."""
    data_fim = datetime.now()
    data_inicio = data_fim - timedelta(days=dias)

    url = (
        "https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
        "CotacaoMoedaPeriodo(moeda=@moeda,dataInicial=@dataInicial,"
        "dataFinalCotacao=@dataFinalCotacao)"
    )
    params = {
        "@moeda": f"'{moeda}'",
        "@dataInicial": f"'{data_inicio.strftime('%m-%d-%Y')}'",
        "@dataFinalCotacao": f"'{data_fim.strftime('%m-%d-%Y')}'",
        "$format": "json",
    }

    print(f"Buscando cotações de {moeda} ({data_inicio.date()} até {data_fim.date()})...")
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()

    registros = response.json().get("value", [])
    print(f"Registros retornados: {len(registros)}")

    pasta_saida = Path("data/bronze")
    pasta_saida.mkdir(parents=True, exist_ok=True)
    arquivo_saida = pasta_saida / f"ptax_{moeda.lower()}_{data_fim.strftime('%Y-%m-%d')}.json"

    with open(arquivo_saida, "w", encoding="utf-8") as f:
        json.dump(registros, f, ensure_ascii=False, indent=2)

    return arquivo_saida


def enviar_para_gcs(arquivo_local: Path, bucket_name: str, caminho_gcs: str) -> None:
    """Envia um arquivo local para um bucket do Google Cloud Storage."""
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(caminho_gcs)
    blob.upload_from_filename(str(arquivo_local))
    print(f"Upload concluído: gs://{bucket_name}/{caminho_gcs}")


if __name__ == "__main__":
    hoje = datetime.now()
    arquivo = extrair_ptax(moeda="USD", dias=30)
    destino = f"bronze/ptax/ano={hoje.strftime('%Y')}/mes={hoje.strftime('%m')}/{arquivo.name}"
    enviar_para_gcs(arquivo, BUCKET_NAME, destino)