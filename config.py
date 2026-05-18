# Tickers a backtestear por defecto. Se sobreescribe con -t en la CLI.
# CL=F = WTI Crude Oil futures | BZ=F = Brent Crude
TICKERS = [
    "CL=F",
]

# Período histórico descargado y usado para el backtest.
# yfinance limita datos intraday (1h) a los últimos 730 días.
START_DATE = "2024-05-01"
END_DATE = "2026-04-01"

# Temporalidad de las velas. yfinance soporta: 1m, 5m, 15m, 30m, 1h, 1d, 1wk.
# Para 4h se descarga 1h y se resamplea automáticamente.
INTERVAL = "4h"

# Capital inicial del portafolio en USD.
INITIAL_CASH = 10_000
# Comisión por trade: 0.001 = 0.1% del valor de la orden (se aplica por separado en entrada y salida).
COMMISSION = 0.001

# --- RSI ---
# Períodos para calcular el RSI.
RSI_PERIOD = 14
# Entrada long: oil puede caer muy fuerte, así que la zona de sobreventa es más profunda.
RSI_MIN = 25
RSI_MAX = 35
# Salida long: el petróleo rebota rápido, salir antes que acciones normales.
RSI_EXIT = 65
# Entrada short: sobrecompra en oil suele ser más extrema.
RSI_SHORT = 72
# Take profit del short: 10% dado que oil tiene movimientos amplios.
SHORT_TP_PCT = 0.1

# --- ATR ---
# Períodos para calcular el ATR.
ATR_PERIOD = 14
# Oil tiene ATR grande naturalmente (~$1-3 por barril). Multiplicador más bajo
# para que el stop no quede demasiado lejos del precio.
ATR_STOP_MULT = 2.0

# --- Sizing ---
# Porcentaje del equity arriesgado por trade: 0.01 = 1%.
# Conservador por la alta volatilidad del petróleo.
RISK_PER_TRADE = 0.02

# Máximo de días que puede durar una posición abierta antes de cerrarla forzosamente.
MAX_HOLD_DAYS = 30

# Velas de espera tras un stop loss antes de permitir nueva entrada.
COOLDOWN_BARS = 5
