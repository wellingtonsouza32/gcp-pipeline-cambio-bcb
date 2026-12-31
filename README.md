# Pipeline ELT de Cotações PTAX (Banco Central) no GCP

Pipeline de Engenharia de Dados ponta a ponta na Google Cloud Platform (GCP) que extrai diariamente as cotações do dólar (PTAX) da API oficial do Banco Central do Brasil, armazena os dados brutos em Data Lake e disponibiliza tabelas particionadas e métricas analíticas no BigQuery, com execução automatizada em container.

## Arquitetura (Medallion: Bronze → Silver → Gold)

```mermaid
flowchart LR
    A[API PTAX - Banco Central] -->|Python / requests| B[Cloud Storage - Bronze JSON]
    B -->|Python / google-cloud-bigquery| C[BigQuery - Silver Particionada]
    C -->|SQL / Window Functions| D[BigQuery - Gold Métricas]
    E[Cloud Scheduler - Seg a Sex 19h] -->|Dispara| F[Cloud Run Jobs - Docker]
    F -->|Executa| A
```

## Stack Utilizada
* **Linguagem:** Python 3.11 (`requests`, `google-cloud-storage`, `google-cloud-bigquery`)
* **Data Lake (Bronze):** Google Cloud Storage (`us-central1`)
* **Data Warehouse (Silver & Gold):** Google BigQuery (tabela particionada por `data_cotacao` + SQL analítico com `QUALIFY`, `LAG()` e média móvel de 7 dias)
* **Compute & Orquestração:** Docker, Cloud Run Jobs e Cloud Scheduler
* **Segurança:** IAM com Conta de Serviço dedicada (`sa-pipeline-bcb`) seguindo o princípio do menor privilégio

## Estrutura do Projeto
```text
├── src/
│   ├── extract.py          # Extrai cotações da API PTAX e envia JSON para o GCS
│   ├── load_bigquery.py    # Lê o GCS, tipa os dados e carrega tabela particionada (Silver)
│   └── main.py             # Orquestra Bronze -> Silver -> Gold em sequência
├── sql/
│   └── gold_cotacoes_metricas.sql  # Gera tabela Gold com variação diária e média móvel
├── Dockerfile
├── .dockerignore
└── requirements.txt
```

## Como Executar Localmente
1. Clone o repositório e crie o ambiente virtual:
   ```bash
   git clone https://github.com/wellingtonsouza32/gcp-pipeline-cambio-bcb.git
   cd gcp-pipeline-cambio-bcb
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. Configure a variável de ambiente apontando para a chave JSON da sua Service Account e execute:
   ```powershell
   $env:GOOGLE_APPLICATION_CREDENTIALS="caminho\para\sua-chave.json"
   python src/main.py
   ```