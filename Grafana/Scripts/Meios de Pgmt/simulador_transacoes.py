#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║         SIMULADOR DE TRANSAÇÕES BANCÁRIAS — CARICA          ║
║  Maze Bank | Fleeca Bank | Union Depository                  ║
╠══════════════════════════════════════════════════════════════╣
║  Ciclos de erro:                                             ║
║  • 4xx → a cada 35 min, dura 1-12 min (oscila com 2xx)      ║
║  • 5xx → a cada 2h,    dura 1-7 min                         ║
║  • 5xx extra → 2x/dia, exatos 4 min (horário aleatório)     ║
╚══════════════════════════════════════════════════════════════╝
"""

import os
import sys
import random
import time
import psycopg2
from datetime import datetime, date, timedelta
from pathlib import Path

# ─── Carrega .env_simulador se existir ────────────────────────
env_file = Path(__file__).parent / ".env_simulador"
if env_file.exists():
    for line in env_file.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

# ─── Configuração do Banco ─────────────────────────────────────
DB_HOST = os.getenv("DB_HOST", "10.0.0.22")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "meu_db")
DB_USER = os.getenv("DB_USER", "admin")
DB_PASS = os.getenv("DB_PASS", "")

# ─── Configuração da Simulação ─────────────────────────────────
BANKS    = ["Mazebank", "Fleecabank", "UnionDepository"]
METHODS  = ["pagamento", "transferencia", "pix", "ted", "doc"]
ENDPOINT = "/api/pagamentos"

CODES_2XX = [200, 200, 200, 200, 201, 204]   # peso maior no 200
CODES_4XX = [400, 401, 403, 404, 422, 429]
CODES_5XX = [500, 502, 503, 504]

# Intervalo normal: 6 a 27 transações por minuto por banco
TX_MIN_POR_MIN = 6
TX_MAX_POR_MIN = 27

# Ciclo 4xx: a cada 35min, dura entre 1 e 12 min
CICLO_4XX_SEG    = 35 * 60
DUR_4XX_MIN_SEG  = 1  * 60
DUR_4XX_MAX_SEG  = 12 * 60

# Ciclo 5xx: a cada 2h, dura entre 1 e 7 min
CICLO_5XX_SEG    = 2  * 3600
DUR_5XX_MIN_SEG  = 1  * 60
DUR_5XX_MAX_SEG  = 7  * 60

# 5xx extra: 2x/dia, exatos 4 min
DUR_5XX_EXTRA_SEG = 4 * 60


# ─── Utilitários ───────────────────────────────────────────────
def log(tag: str, msg: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] [{tag}] {msg}", flush=True)


def conectar() -> psycopg2.extensions.connection:
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
        user=DB_USER, password=DB_PASS,
        connect_timeout=10
    )


def gerar_tempo_resposta_ms(codigo: int) -> int:
    if 200 <= codigo <= 299:
        return random.randint(80, 330)

    if 400 <= codigo <= 499:
        return random.randint(300, 1000)

    if 500 <= codigo <= 599:
        return random.randint(1200, 3700)

    return random.randint(100, 600)


def inserir(conn, banco: str, codigo: int, valor: int):
    tempo_resposta_ms = gerar_tempo_resposta_ms(codigo)

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO transacoes_bancos
                (banco, data_inicio, codigo_resultado, valor, metodo, endpoint, tempo_resposta_ms)
            VALUES (%s, NOW(), %s, %s, %s, %s, %s)
            """,
            (banco, codigo, valor, random.choice(METHODS), ENDPOINT, tempo_resposta_ms)
        )
    conn.commit()


def gerar_horarios_extras_dia() -> list:
    """
    Gera 2 timestamps aleatórios para o dia atual.
    Condições:
      - No futuro (mínimo 10min daqui)
      - Separados entre si por pelo menos 15 min
      - Distribuídos: um entre 08h-14h e outro entre 15h-22h
    """
    agora  = datetime.now()
    hoje   = agora.date()
    janelas = [
        (8, 14),   # manhã/almoço
        (15, 22),  # tarde/noite
    ]
    horarios = []
    for (h_ini, h_fim) in janelas:
        for _ in range(200):
            h = random.randint(h_ini, h_fim - 1)
            m = random.randint(0, 59)
            ts = datetime(hoje.year, hoje.month, hoje.day, h, m)
            # Precisa ser pelo menos 10 min no futuro
            if ts <= agora + timedelta(minutes=10):
                continue
            # Separação mínima de 15 min dos outros horários já definidos
            conflito = any(
                abs((ts - outro).total_seconds()) < 900
                for outro in horarios
            )
            if not conflito:
                horarios.append(ts)
                break
    return sorted(horarios)


# ─── Simulador Principal ───────────────────────────────────────
class Simulador:
    def __init__(self):
        self.conn          = None
        self.modo          = "2xx"    # "2xx" | "4xx" | "5xx" | "5xx_extra"
        self.modo_fim_ts   = 0.0      # epoch quando o modo de erro acaba

        agora = time.time()
        self.proximo_4xx   = agora + CICLO_4XX_SEG
        self.proximo_5xx   = agora + CICLO_5XX_SEG

        self.dia_atual     = date.today()
        self.extras_dia    = gerar_horarios_extras_dia()
        self.extras_usados = set()

        self._reconectar()

        log("INIT", f"Simulação iniciada | modo={self.modo}")
        log("INIT", f"Próximo 4xx → {datetime.fromtimestamp(self.proximo_4xx).strftime('%H:%M:%S')}")
        log("INIT", f"Próximo 5xx → {datetime.fromtimestamp(self.proximo_5xx).strftime('%H:%M:%S')}")
        if self.extras_dia:
            log("INIT", f"5xx extras hoje → {[t.strftime('%H:%M') for t in self.extras_dia]}")
        else:
            log("INIT", "Nenhum 5xx extra possível hoje (sem janela futura disponível)")

    def _reconectar(self):
        try:
            if self.conn:
                self.conn.close()
        except Exception:
            pass
        self.conn = conectar()
        log("DB", f"Conectado em {DB_HOST}:{DB_PORT}/{DB_NAME}")

    def _verificar_virada_de_dia(self):
        hoje = date.today()
        if hoje != self.dia_atual:
            self.dia_atual     = hoje
            self.extras_dia    = gerar_horarios_extras_dia()
            self.extras_usados = set()
            log("DIA", f"Novo dia! 5xx extras → {[t.strftime('%H:%M') for t in self.extras_dia]}")

    def _modo_esta_ativo(self) -> bool:
        """Retorna True se ainda estamos dentro de uma janela de erro."""
        return self.modo != "2xx" and time.time() < self.modo_fim_ts

    def _iniciar_modo(self, novo_modo: str, duracao_seg: int):
        self.modo        = novo_modo
        self.modo_fim_ts = time.time() + duracao_seg
        fim_str = datetime.fromtimestamp(self.modo_fim_ts).strftime("%H:%M:%S")
        log(novo_modo.upper(), f"Janela iniciada — duração: {duracao_seg//60}min {duracao_seg%60}s | termina às {fim_str}")

    def _atualizar_modo(self):
        agora    = time.time()
        agora_dt = datetime.now()

        # Se ainda está em janela de erro ativa, mantém
        if self._modo_esta_ativo():
            return

        # Voltou ao normal → loga transição
        if self.modo != "2xx":
            log("NORMAL", f"Janela {self.modo} encerrada → retornando ao modo 2xx")
            self.modo = "2xx"

        # ── Prioridade 1: 5xx EXTRAS do dia ──────────────────────
        for idx, ts in enumerate(self.extras_dia):
            if idx in self.extras_usados:
                continue
            delta = (ts - agora_dt).total_seconds()
            if -30 <= delta <= 60:   # janela de disparo de ±30s a 1min
                self.extras_usados.add(idx)
                self._iniciar_modo("5xx_extra", DUR_5XX_EXTRA_SEG)
                return

        # ── Prioridade 2: Ciclo 5xx a cada 2h ────────────────────
        if agora >= self.proximo_5xx:
            dur = random.randint(DUR_5XX_MIN_SEG, DUR_5XX_MAX_SEG)
            self._iniciar_modo("5xx", dur)
            self.proximo_5xx = agora + CICLO_5XX_SEG
            log("5XX", f"Próximo ciclo 5xx → {datetime.fromtimestamp(self.proximo_5xx).strftime('%H:%M:%S')}")
            return

        # ── Prioridade 3: Ciclo 4xx a cada 35min ─────────────────
        if agora >= self.proximo_4xx:
            dur = random.randint(DUR_4XX_MIN_SEG, DUR_4XX_MAX_SEG)
            self._iniciar_modo("4xx", dur)
            self.proximo_4xx = agora + CICLO_4XX_SEG
            log("4XX", f"Próximo ciclo 4xx → {datetime.fromtimestamp(self.proximo_4xx).strftime('%H:%M:%S')}")
            return

    def _sortear_codigo(self) -> int:
        """Sorteia código HTTP de acordo com o modo atual."""
        if self.modo in ("5xx", "5xx_extra"):
            return random.choice(CODES_5XX)
        elif self.modo == "4xx":
            # ~15% das transações oscilam com 2xx durante janela 4xx
            if random.random() < 0.15:
                return random.choice(CODES_2XX)
            return random.choice(CODES_4XX)
        else:
            return random.choice(CODES_2XX)

    def _inserir_tick(self):
        """
        Tick de 1 segundo.
        Probabilidade de inserir = (tx_por_min / 60) por banco.
        tx_por_min é sorteado a cada tick para dar variação natural.
        """
        tx_por_min = random.randint(TX_MIN_POR_MIN, TX_MAX_POR_MIN)
        prob       = tx_por_min / 60.0

        for banco in BANKS:
            if random.random() < prob:
                codigo = self._sortear_codigo()
                valor  = random.randint(1, 25)
                inserir(self.conn, banco, codigo, valor)

    def rodar(self):
        log("RUN", "Pressione Ctrl+C para encerrar.\n")
        while True:
            try:
                self._verificar_virada_de_dia()
                self._atualizar_modo()
                self._inserir_tick()
                time.sleep(1)

            except psycopg2.OperationalError as err:
                log("ERRO", f"Falha na conexão — tentando reconectar em 10s... ({err})")
                time.sleep(10)
                try:
                    self._reconectar()
                except Exception as e2:
                    log("ERRO", f"Reconexão falhou: {e2}")

            except KeyboardInterrupt:
                log("STOP", "Simulação encerrada pelo usuário.")
                try:
                    self.conn.close()
                except Exception:
                    pass
                sys.exit(0)

            except Exception as err:
                log("ERRO", f"Erro inesperado: {err}")
                time.sleep(5)


# ─── Entry Point ───────────────────────────────────────────────
if __name__ == "__main__":
    Simulador().rodar()
