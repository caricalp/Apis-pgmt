# 🏦 Apis-pgmt — Simulador Bancário & Observabilidade SRE (Maze Bank | Fleeca | Union Depository)

Laboratório de observabilidade financeira e engenharia de confiabilidade (**SRE**) simulando APIs de meios de pagamento (**PIX, TED, DOC, Transferência e Pagamento**) para três bancos fictícios inspirados em GTA (**Mazebank**, **Fleecabank** e **UnionDepository**), com persistência contínua no **PostgreSQL** e visualização de **SLA, Throughput (TPM), Latência (Média / p95 / Máximo)** e **Erros HTTP (2xx / 4xx / 5xx)** no **Grafana Cloud**.

---

## 🎯 O que foi implementado

* **Simulador Contínuo em Python (`src/simulador.py`)**:
  * Cria automaticamente o schema no PostgreSQL (`transacoes_bancos` e `status_heist`) com índices otimizados.
  * Realiza backfill inicial de 2 horas para gráficos imediatos.
  * Simula de **6 a 27 transações/minuto por banco** com ciclos realistas de degradação:
    * **4xx** a cada 35 min (duração de 1 a 12 min, oscilando com ~15% de 2xx) — latência 300–1000 ms.
    * **5xx** a cada 2h (duração de 1 a 7 min) — latência 1200–3700 ms.
    * **5xx extra** 2x por dia (duração exata de 4 min em horários aleatórios).
* **Queries SQL para Grafana (`Grafana/Dashboards/`)**:
  * `APIdePagamentos.sql`: Série temporal `2xx`, `4xx`, `5xx` por minuto.
  * `TempMédio_p95_Max.sql`: Latência Média, p95 e Máxima por minuto.
  * `temp_respostasAPI_ms.sql`: Tempo médio de resposta por minuto.
  * `Volume_Por_Faixa_Latencia.sql`: Distribuição por faixas de latência (`< 250ms` até `> 3s`).
  * `PainelExecutivo_Heist.sql`: CTE completa com Disponibilidade Global e por Banco, Total Autorizado, TPM e Motivos de Recusa.

---

## 📂 Estrutura do Projeto

```text
Apis-pgmt/
├── src/
│   ├── simulador.py                      # Simulador contínuo PostgreSQL (Maze Bank, Fleeca, Union)
│   └── Dockerfile                        # Imagem Python 3.11 leve
├── k8s/
│   └── k3s-deployment.yaml               # Deployment Kubernetes (namespace simulations)
├── Grafana/
│   ├── Dashboards/
│   │   ├── APIdePagamentos.sql
│   │   ├── PainelExecutivo_Heist.sql
│   │   ├── TempMédio_p95_Max.sql
│   │   ├── Volume_Por_Faixa_Latencia.sql
│   │   └── temp_respostasAPI_ms.sql
│   └── Scripts/
├── .env.example
├── requirements.txt
└── README.md
```

---

## ▶️ Como Executar no Kubernetes (K3s)

```bash
docker build -t local/gta-banks-simulator:latest -f src/Dockerfile .
docker save local/gta-banks-simulator:latest | k3s ctr images import -
kubectl apply -f k8s/k3s-deployment.yaml
```
