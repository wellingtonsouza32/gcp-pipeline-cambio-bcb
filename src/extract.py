import json
from datetime import datetime, timedelta
from pathlib import Path
import requests


def extrair_ptax(moeda: str = "USD", dias: int = 30) -> Path:
    """Extrai cotações PTAX do Banco Central dos últimos N dias e salva em JSON local."""
    data_fim = datetime.now()
    data_inicio = data_fim - timedelta(days=dias)

    # A API do Banco Central exige o formato MM-DD-AAAA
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

    dados = response.json()
    registros = dados.get("value", [])
    print(f"Registros retornados: {len(registros)}")

    pasta_saida = Path("data/bronze")
    pasta_saida.mkdir(parents=True, exist_ok=True)
    arquivo_saida = pasta_saida / f"ptax_{moeda.lower()}_{data_fim.strftime('%Y-%m-%d')}.json"

    with open(arquivo_saida, "w", encoding="utf-8") as f:
        json.dump(registros, f, ensure_ascii=False, indent=2)

    print(f"Arquivo salvo em: {arquivo_saida}")
    return arquivo_saida


if __name__ == "__main__":
    extrair_ptax(moeda="USD", dias=30)