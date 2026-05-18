# Backtesting Portfolio

Python swing-trading backtest framework. Estrategia RSI mean-reversion con gestión de riesgo por ATR.

## Stack

- **backtesting.py** — motor de backtest
- **yfinance** — datos históricos (cache local en `.cache/*.pkl`)
- **ta** — indicadores (RSI, ATR)
- **Python 3.14** en `.venv/`

## Archivos clave

| Archivo | Rol |
|---|---|
| `config.py` | Tickers, fechas, intervalo, parámetros de la estrategia |
| `data.py` | Descarga yfinance con cache; resamplea 1h→4h automáticamente |
| `strategy.py` | Clase `MomentumSwing(Strategy)` — lógica long/short |
| `run_backtest.py` | CLI runner; imprime métricas y tabla de trades |

## Estrategia actual (`MomentumSwing`)

**Long** — RSI entra en sobreventa (25–35), sale con RSI≥65 o stop-loss.  
**Short** — RSI en sobrecompra extrema (>72), TP en −10%, stop en +2×ATR.  
**Sizing** — `(equity × RISK_PER_TRADE) / (ATR_STOP_MULT × ATR)`, capped al 99% del equity.  
**Cooldown** — 5 velas de espera tras un stop-loss antes de nueva entrada.

Config actual: `CL=F` (WTI), velas 4h, 2024-05-01 → 2026-04-01, riesgo 2%/trade.

## Comandos

```bash
# Correr con tickers del config
.venv/bin/python run_backtest.py

# Tickers custom
.venv/bin/python run_backtest.py -t TSLA AMZN META GOOGL

# Generar reporte HTML interactivo
.venv/bin/python run_backtest.py --plot
# → .cache/{TICKER}_report.html
```

## Cache

`.cache/` guarda `.pkl` nombrados `{TICKER}_{START}_{END}_{INTERVAL}.pkl`.  
Borrar el `.pkl` del ticker fuerza re-descarga en el próximo run.

## Parámetros clave (`config.py`)

| Param | Valor | Descripción |
|---|---|---|
| `INTERVAL` | `"4h"` | Temporalidad (yfinance descarga 1h, se resamplea) |
| `RSI_MIN/MAX` | 25/35 | Zona de entrada long (sobreventa) |
| `RSI_EXIT` | 65 | Salida long por RSI |
| `RSI_SHORT` | 72 | Entrada short (sobrecompra) |
| `SHORT_TP_PCT` | 0.10 | Take profit short (10%) |
| `ATR_STOP_MULT` | 2.0 | Multiplicador ATR para stop |
| `RISK_PER_TRADE` | 0.02 | 2% del equity por trade |
| `COOLDOWN_BARS` | 5 | Velas de espera post stop-loss |
| `MAX_HOLD_DAYS` | 30 | Cierre forzoso si se supera |

## Ideas pendientes (del README)

- Walk-forward optimization fuera de muestra
- Backtest multi-ticker simultáneo con rebalanceo
- Filtro de régimen (VIX, breadth)
- Equity curve vs benchmark en un solo gráfico
