# Backtesting Portfolio

Framework simple de backtesting en Python para estrategias swing sobre acciones y ETFs de US.

---

## Conceptos de backtesting

**Backtesting** es simular una estrategia de trading sobre datos históricos para evaluar cómo habría funcionado antes de arriesgar capital real.

### Elementos fundamentales

| Concepto | Descripción |
|---|---|
| **Universo** | Qué instrumentos opera la estrategia (acciones, ETFs, cripto) |
| **Señal de entrada** | Condición que dispara una compra (ej: cruce de medias, breakout) |
| **Señal de salida** | Stop-loss, take-profit, trailing stop o señal opuesta |
| **Position sizing** | Cuánto capital arriesgar por operación (% fijo, volatilidad, Kelly) |
| **Costos** | Comisiones, spread y slippage — ignorarlos infla resultados |

### Métricas clave

- **CAGR** — retorno anualizado compuesto
- **Sharpe Ratio** — retorno ajustado por volatilidad (>1 bueno, >2 excelente)
- **Sortino Ratio** — como Sharpe pero penaliza solo volatilidad a la baja
- **Max Drawdown** — peor caída pico-a-valle (mide el peor momento emocional)
- **Calmar Ratio** — CAGR / Max Drawdown
- **Win Rate** — % de trades ganadores
- **Profit Factor** — ganancias brutas / pérdidas brutas (>1.5 aceptable)
- **Expectancy** — ganancia esperada promedio por trade

### Sesgos a evitar

- **Look-ahead bias** — usar datos del futuro para decidir en el pasado
- **Survivorship bias** — backtest solo con empresas que siguen vivas hoy
- **Overfitting** — optimizar tantos parámetros que la estrategia memoriza el pasado y falla en el futuro
- **Costos irreales** — olvidar comisiones, spread o slippage

---

## Estrategia implementada: Momentum Swing

Estrategia long-only de seguimiento de tendencia con filtro de momentum y gestión de riesgo por volatilidad.

### Reglas de entrada (todas deben cumplirse)

1. `Close > SMA(200)` — tendencia alcista de largo plazo
2. `Close > SMA(50)` — tendencia intermedia alcista
3. `Close` rompe máximo de 20 días — breakout (momentum)
4. `RSI(14)` entre 40 y 70 — evita comprar en sobrecompra extrema

### Reglas de salida

- **Trailing stop**: `3 × ATR(14)` desde el máximo alcanzado
- **Stop de tendencia**: cierre si `Close < SMA(50)`

### Position sizing

Riesgo fijo del **1% del capital** por operación. El tamaño se calcula con la distancia al stop (ATR), de modo que cada trade arriesga la misma cantidad en dólares sin importar la volatilidad del activo.

```
size = (equity × 0.01) / (3 × ATR)
```

---

## Estructura del proyecto

```
backtesting-portfolio/
├── requirements.txt     # dependencias
├── config.py            # tickers, fechas y parámetros
├── data.py              # descarga con cache local
├── strategy.py          # clase MomentumSwing
├── run_backtest.py      # runner principal
└── .cache/              # datos históricos y reportes HTML
```

### Stack

- **[backtesting.py](https://kernc.github.io/backtesting.py/)** — motor de backtest
- **yfinance** — datos históricos gratuitos
- **ta** — indicadores técnicos (RSI, ATR)
- **pandas / numpy** — manipulación de datos

---

## Instalación

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Uso

### Correr el backtest con los tickers de `config.py`

```bash
.venv/bin/python run_backtest.py
```

### Correr con tickers personalizados

```bash
.venv/bin/python run_backtest.py -t TSLA AMZN META GOOGL
```

### Generar reportes HTML interactivos

```bash
.venv/bin/python run_backtest.py --plot
```

Los reportes se guardan en `.cache/{TICKER}_report.html`.

### Configurar tickers por defecto

Edita `config.py`:

```python
TICKERS = ["SPY", "QQQ", "AAPL", "MSFT", "NVDA"]
START_DATE = "2015-01-01"
END_DATE = "2025-01-01"
INITIAL_CASH = 10_000
COMMISSION = 0.001
```

---

## Resultados del backtest base (2015–2025)

| Ticker | Retorno | Buy & Hold | Sharpe | Max DD | Trades | Win Rate |
|--------|--------:|-----------:|-------:|-------:|-------:|---------:|
| SPY    | +16.8%  | +238%      | 0.72   | -3.8%  | 38     | 42%      |
| QQQ    | +19.4%  | +407%      | —      | —      | 37     | 46%      |
| AAPL   | +20.5%  | +900%      | —      | —      | 37     | 32%      |
| MSFT   | +21.3%  | +913%      | —      | —      | 46     | 41%      |
| NVDA   | +50.7%  | +19730%    | 0.97   | -7.3%  | 35     | 43%      |

### Interpretación

La estrategia **no bate buy-and-hold** en un mercado alcista secular, y eso es esperable:

1. **Position sizing conservador**: con 1% de riesgo y stop de 3×ATR, la exposición promedio es baja (volatilidad anual 2-4% vs ~15% del índice). La estrategia está semi-invertida.
2. **Filtros estrictos**: solo 35-46 trades en 10 años — está fuera del mercado la mayor parte del tiempo.

**Lo bueno**: drawdown máximo muy bajo (-3% a -7%) y Sharpe razonable. Es una estrategia de **preservación de capital** más que de maximización de retornos.

---

## Parámetros ajustables (`config.py`)

| Parámetro | Default | Descripción |
|---|---|---|
| `SMA_LONG` | 200 | Media móvil de tendencia larga |
| `SMA_MID` | 50 | Media móvil de tendencia intermedia |
| `BREAKOUT_LOOKBACK` | 20 | Días para calcular máximo de breakout |
| `RSI_PERIOD` | 14 | Período del RSI |
| `RSI_MIN` / `RSI_MAX` | 40 / 70 | Rango aceptable de RSI para entrar |
| `ATR_PERIOD` | 14 | Período del ATR |
| `ATR_STOP_MULT` | 3.0 | Múltiplo del ATR para el trailing stop |
| `RISK_PER_TRADE` | 0.01 | Fracción del capital a arriesgar por trade |
| `COMMISSION` | 0.001 | Comisión por operación (0.1%) |

---

## Ideas para mejorar

- Subir `RISK_PER_TRADE` a 0.02-0.03 para más exposición
- Relajar filtros (solo SMA200 + breakout, sin RSI) para más trades
- Walk-forward optimization para validar parámetros fuera de muestra
- Backtest de portfolio (múltiples tickers simultáneos con rebalanceo)
- Agregar filtro de régimen de mercado (VIX, breadth)
- Comparar equity curves vs benchmark en un solo gráfico
