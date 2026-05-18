import numpy as np
import pandas as pd
from backtesting import Strategy
from ta.momentum import RSIIndicator
from ta.volatility import AverageTrueRange

import config


def _rsi(close, period):
    return RSIIndicator(pd.Series(close), window=period).rsi()


def _atr(high, low, close, period):
    return AverageTrueRange(
        pd.Series(high), pd.Series(low), pd.Series(close), window=period
    ).average_true_range()


class MomentumSwing(Strategy):
    rsi_period    = config.RSI_PERIOD
    rsi_min       = config.RSI_MIN
    rsi_max       = config.RSI_MAX
    rsi_exit      = config.RSI_EXIT
    rsi_short     = config.RSI_SHORT
    short_tp_pct  = config.SHORT_TP_PCT
    atr_period    = config.ATR_PERIOD
    atr_mult      = config.ATR_STOP_MULT
    risk          = config.RISK_PER_TRADE
    cooldown_bars = config.COOLDOWN_BARS

    # Almacenamiento a nivel de clase: accesible desde fuera tras bt.run()
    trade_entry_rsi: list   = []
    trade_stop_price: list  = []
    trade_exit_reason: list = []
    trade_side: list        = []
    trade_entry_price: list = []
    trade_entry_time: list  = []
    trade_size: list        = []

    def init(self):
        close = self.data.Close
        high  = self.data.High
        low   = self.data.Low

        self.rsi = self.I(_rsi, close, self.rsi_period)
        self.atr = self.I(_atr, high, low, close, self.atr_period)

        self.entry_bar        = None
        self.stop_price       = None
        self.short_entry_price = None
        self.short_stop_price  = None
        self.cooldown_until   = -1

        MomentumSwing.trade_entry_rsi   = []
        MomentumSwing.trade_stop_price  = []
        MomentumSwing.trade_exit_reason = []
        MomentumSwing.trade_side        = []
        MomentumSwing.trade_entry_price = []
        MomentumSwing.trade_entry_time  = []
        MomentumSwing.trade_size        = []

    def _calc_size(self, price, atr):
        stop_distance = self.atr_mult * atr
        if stop_distance <= 0:
            return None, None
        risk_capital  = self.equity * self.risk
        size_units    = risk_capital / stop_distance
        size_fraction = min((size_units * price) / self.equity, 0.99)
        if size_fraction <= 0:
            return None, None
        return size_fraction, stop_distance

    def next(self):
        price       = self.data.Close[-1]
        atr         = self.atr[-1]
        current_bar = len(self.data) - 1

        if np.isnan(atr):
            return

        # --- Gestión de posición LARGA ---
        if self.position.is_long:
            if self.rsi[-1] >= self.rsi_exit:
                MomentumSwing.trade_exit_reason.append(f"RSI>={self.rsi_exit} ({self.rsi[-1]:.1f})")
                self.position.close()
                self.entry_bar  = None
                self.stop_price = None
                return

            if price <= self.stop_price:
                MomentumSwing.trade_exit_reason.append(f"StopLoss (${self.stop_price:.2f})")
                self.position.close()
                self.entry_bar      = None
                self.stop_price     = None
                self.cooldown_until = current_bar + self.cooldown_bars
                return

            return

        # --- Gestión de posición CORTA ---
        if self.position.is_short:
            tp_price = self.short_entry_price * (1 - self.short_tp_pct)
            if price <= tp_price:
                MomentumSwing.trade_exit_reason.append(
                    f"TP +{self.short_tp_pct*100:.0f}% (${tp_price:.2f})"
                )
                self.position.close()
                self.short_entry_price = None
                self.short_stop_price  = None
                return

            if price >= self.short_stop_price:
                MomentumSwing.trade_exit_reason.append(
                    f"StopLoss Short (${self.short_stop_price:.2f})"
                )
                self.position.close()
                self.short_entry_price = None
                self.short_stop_price  = None
                return

            return

        # --- Sin posición: buscar entrada ---
        if current_bar < self.cooldown_until:
            return

        size_fraction, stop_distance = self._calc_size(price, atr)
        if size_fraction is None:
            return

        # Entrada LARGA: RSI en sobreventa (30–35)
        if self.rsi_min <= self.rsi[-1] <= self.rsi_max:
            stop = price - stop_distance
            self.buy(size=size_fraction)
            self.entry_bar  = current_bar
            self.stop_price = stop
            MomentumSwing.trade_entry_rsi.append(round(float(self.rsi[-1]), 1))
            MomentumSwing.trade_stop_price.append(round(float(stop), 2))
            MomentumSwing.trade_side.append("LONG")
            MomentumSwing.trade_entry_price.append(round(float(price), 4))
            MomentumSwing.trade_entry_time.append(self.data.index[-1])
            MomentumSwing.trade_size.append(round(float(size_fraction), 4))
            return

        # Entrada CORTA: RSI en sobrecompra extrema (>75)
        if self.rsi[-1] > self.rsi_short:
            stop = price + stop_distance
            self.sell(size=size_fraction)
            self.short_entry_price = price
            self.short_stop_price  = stop
            MomentumSwing.trade_entry_rsi.append(round(float(self.rsi[-1]), 1))
            MomentumSwing.trade_stop_price.append(round(float(stop), 2))
            MomentumSwing.trade_side.append("SHORT")
            MomentumSwing.trade_entry_price.append(round(float(price), 4))
            MomentumSwing.trade_entry_time.append(self.data.index[-1])
            MomentumSwing.trade_size.append(round(float(size_fraction), 4))
