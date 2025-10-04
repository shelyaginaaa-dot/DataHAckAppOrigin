"""
GUI интерфейс для торгового бота с Finam TradeAPI
Полная интеграция: чат, бэктестинг, управление портфелем, подтверждения
"""

import sys
import json
import os
from datetime import datetime
from typing import List, Dict, Any
import pandas as pd
import numpy as np

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QLineEdit, QPushButton, QLabel, QSplitter, QFrame,
    QScrollArea, QGroupBox, QGridLayout, QMessageBox, QSlider, QComboBox,
    QTabWidget, QPlainTextEdit, QDialog, QDialogButtonBox, QCheckBox
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, Slot, QUrl
from PySide6.QtWidgets import QSizePolicy
from PySide6.QtGui import QFont, QPalette, QColor
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

# Matplotlib для графиков
try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
    from matplotlib.figure import Figure
    import matplotlib.dates as mdates
    from matplotlib.patches import Rectangle
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    print("⚠️ Matplotlib не установлен. Графики будут недоступны.")
    MATPLOTLIB_AVAILABLE = False

import config

# Windows beep (fallback)
try:
    import winsound  # type: ignore
except Exception:
    winsound = None

# Импорт нового Finam-based LLM клиента
try:
    from llm_finam_client import LLMFinamClient
    FINAM_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  Ошибка импорта LLMFinamClient: {e}")
    FINAM_AVAILABLE = False

# Импорты для бектестинга
backtesting_path = os.path.join(os.path.dirname(__file__), 'backtesting')
if backtesting_path not in sys.path:
    sys.path.insert(0, backtesting_path)

try:
    from text_to_strategy import text_to_strategy_json, validate_strategy_json
    from json_strategy_engine import run_json_strategy
    BACKTEST_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  Ошибка импорта бэктестинга: {e}")
    BACKTEST_AVAILABLE = False


class ChatMessage:
    """Класс для представления сообщения в чате"""
    
    def __init__(self, text: str, is_user: bool = True, timestamp: datetime = None):
        self.text = text
        self.is_user = is_user
        self.timestamp = timestamp or datetime.now()
    
    def to_html(self) -> str:
        """Конвертация в HTML для отображения"""
        time_str = self.timestamp.strftime("%H:%M:%S")
        
        if self.is_user:
            bg_color = "#007acc"
            text_color = "#ffffff"
            border_color = "#005a9e"
            align = "right"
            margin_side = "left"
        else:
            bg_color = "#f8f9fa"
            text_color = "#2c3e50"
            border_color = "#e9ecef"
            align = "left"
            margin_side = "right"
        
        newline = '\n'
        return f"""
        <div style="margin: 16px 12px; text-align: {align};">
            <div style="
                background-color: {bg_color}; 
                color: {text_color}; 
                padding: 16px 20px; 
                border-radius: 16px; 
                border: 1px solid {border_color};
                display: inline-block; 
                max-width: 80%;
                word-wrap: break-word;
                box-shadow: 0 4px 12px rgba(0,0,0,0.08);
                line-height: 1.5;
                font-size: 14px;
                position: relative;
            ">
                {self.text.replace(newline, '<br>')}
            </div>
            <div style="
                font-size: 11px; 
                color: #6c757d; 
                margin-top: 6px; 
                margin-{margin_side}: 12px;
                font-weight: 500;
            ">
                {time_str}
            </div>
        </div>
        """


class ConfirmationDialog(QDialog):
    """Диалог подтверждения торговой операции"""
    
    def __init__(self, operation: str, symbol: str, quantity: float, price: float = None, parent=None):
        super().__init__(parent)
        
        self.setWindowTitle("Подтверждение операции")
        self.setMinimumWidth(400)
        
        layout = QVBoxLayout(self)
        
        # Заголовок
        title = QLabel(f"⚠️ Подтверждение {operation}")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        
        # Детали операции
        details_frame = QFrame()
        details_frame.setFrameStyle(QFrame.StyledPanel)
        details_layout = QVBoxLayout(details_frame)
        
        info_font = QFont("Segoe UI", 12)
        
        symbol_label = QLabel(f"Инструмент: {symbol}")
        symbol_label.setFont(info_font)
        details_layout.addWidget(symbol_label)
        
        qty_label = QLabel(f"Количество: {quantity}")
        qty_label.setFont(info_font)
        details_layout.addWidget(qty_label)
        
        if price:
            price_label = QLabel(f"Цена: {price:.2f}₽")
            price_label.setFont(info_font)
            details_layout.addWidget(price_label)
            
            total = quantity * price
            total_label = QLabel(f"Сумма: {total:,.2f}₽")
            total_label.setFont(QFont("Segoe UI", 14, QFont.Bold))
            total_label.setStyleSheet("color: #007acc;")
            details_layout.addWidget(total_label)
        
        layout.addWidget(details_frame)
        
        # Предупреждение
        warning = QLabel("Вы уверены, что хотите выполнить эту операцию?")
        warning.setWordWrap(True)
        warning.setAlignment(Qt.AlignCenter)
        warning.setStyleSheet("color: #dc3545; margin: 10px;")
        layout.addWidget(warning)
        
        # Кнопки
        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        # Стилизация кнопок
        ok_button = buttons.button(QDialogButtonBox.Ok)
        ok_button.setText("Подтвердить")
        ok_button.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        
        cancel_button = buttons.button(QDialogButtonBox.Cancel)
        cancel_button.setText("Отмена")
        cancel_button.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)


class WorkerThread(QThread):
    """Поток для асинхронной обработки сообщений"""
    
    response_ready = Signal(str)
    error_occurred = Signal(str)
    
    def __init__(self, llm_client, message):
        super().__init__()
        self.llm_client = llm_client
        self.message = message
    
    def run(self):
        try:
            response = self.llm_client.process_message(self.message)
            self.response_ready.emit(response)
        except Exception as e:
            self.error_occurred.emit(str(e))


class BacktestChart(QWidget):
    """Виджет для отображения богатого графика результатов бэктеста"""
    
    def __init__(self):
        super().__init__()
        self.figure = None
        self.canvas = None
        self.init_ui()
    
    def init_ui(self):
        """Инициализация интерфейса"""
        layout = QVBoxLayout(self)
        
        if MATPLOTLIB_AVAILABLE:
            # Создаем matplotlib figure
            self.figure = Figure(figsize=(12, 8), dpi=100)
            self.canvas = FigureCanvas(self.figure)
            layout.addWidget(self.canvas)
        else:
            # Заглушка если matplotlib недоступен
            label = QLabel("📊 Графики недоступны (matplotlib не установлен)")
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("color: #666; font-size: 14px; padding: 50px;")
            layout.addWidget(label)
    
    def plot_backtest_results(self, results: dict, price_data: pd.DataFrame = None):
        """Создает красивый график результатов бэктеста"""
        if not MATPLOTLIB_AVAILABLE or self.figure is None:
            return
        
        self.figure.clear()
        
        # Настройка стиля matplotlib
        plt.style.use('default')
        self.figure.patch.set_facecolor('#f8f9fa')
        
        # Извлекаем данные
        strategy = results.get('strategy', {})
        trades_data = results.get('trades_data', [])
        equity_curve = results.get('equity_curve', [])
        
        # Создаем сетку субплотов с лучшими пропорциями
        gs = self.figure.add_gridspec(3, 2, height_ratios=[3, 1.2, 1], hspace=0.4, wspace=0.3)
        
        # 1. Основной график: Цена + Сделки
        ax1 = self.figure.add_subplot(gs[0, :])
        ax1.set_facecolor('#ffffff')
        
        if price_data is not None and not price_data.empty:
            # График цены с красивым стилем
            ax1.plot(price_data.index, price_data['Close'], 
                    color='#1f77b4', linewidth=2.5, label='Цена закрытия', alpha=0.9)
            
            # Отмечаем сделки с улучшенным дизайном
            buy_dates, buy_prices = [], []
            sell_dates, sell_prices = [], []
            
            for trade in trades_data:
                if trade.get('type') == 'buy':
                    buy_dates.append(trade['datetime'])
                    buy_prices.append(trade['price'])
                elif trade.get('type') == 'sell':
                    sell_dates.append(trade['datetime'])
                    sell_prices.append(trade['price'])
            
            if buy_dates:
                ax1.scatter(buy_dates, buy_prices, 
                          color='#2ecc71', s=150, marker='^', 
                          label='Покупка', zorder=5, edgecolors='white', linewidth=2,
                          alpha=0.9)
            
            if sell_dates:
                ax1.scatter(sell_dates, sell_prices, 
                          color='#e74c3c', s=150, marker='v', 
                          label='Продажа', zorder=5, edgecolors='white', linewidth=2,
                          alpha=0.9)
        
        # Красивое форматирование основного графика
        ax1.set_title(f"{strategy.get('name', 'Стратегия')} • {strategy.get('symbol', 'N/A')}", 
                     fontsize=16, fontweight='bold', pad=20, color='#2c3e50')
        ax1.set_ylabel('Цена (₽)', fontsize=12, fontweight='600', color='#34495e')
        ax1.grid(True, alpha=0.3, linestyle='-', linewidth=0.5)
        ax1.legend(loc='upper left', frameon=True, fancybox=True, shadow=True, 
                  fontsize=10, framealpha=0.9)
        
        # Красивое форматирование дат на оси X
        if price_data is not None and not price_data.empty:
            ax1.xaxis.set_major_formatter(mdates.DateFormatter('%d.%m\n%H:%M'))
            ax1.xaxis.set_major_locator(mdates.HourLocator(interval=max(1, len(price_data)//8)))
        
        ax1.tick_params(axis='x', rotation=0, labelsize=9)
        ax1.tick_params(axis='y', labelsize=10)
        
        # Убираем верхнюю и правую границы
        ax1.spines['top'].set_visible(False)
        ax1.spines['right'].set_visible(False)
        ax1.spines['left'].set_color('#bdc3c7')
        ax1.spines['bottom'].set_color('#bdc3c7')
        
        # 2. Кривая капитала
        ax2 = self.figure.add_subplot(gs[1, 0])
        ax2.set_facecolor('#ffffff')
        
        if equity_curve:
            dates = [point['datetime'] for point in equity_curve]
            values = [point['value'] for point in equity_curve]
            
            # Определяем цвет на основе прибыльности
            initial_cash = results.get('initial_cash', 10000)
            final_value = values[-1] if values else initial_cash
            is_profitable = final_value >= initial_cash
            
            color = '#27ae60' if is_profitable else '#e74c3c'
            
            ax2.plot(dates, values, color=color, linewidth=3, alpha=0.9)
            ax2.fill_between(dates, values, initial_cash, alpha=0.2, color=color)
            
            # Линия начального капитала
            ax2.axhline(y=initial_cash, color='#95a5a6', linestyle='--', 
                       alpha=0.8, linewidth=2, label=f'Начальный: ${initial_cash:,.0f}')
        
        ax2.set_title('$ Динамика капитала', fontsize=12, fontweight='bold', color='#2c3e50')
        ax2.set_ylabel('Капитал ($)', fontsize=10, color='#34495e')
        ax2.grid(True, alpha=0.3)
        ax2.legend(fontsize=9, framealpha=0.9)
        
        # Форматирование дат для кривой капитала
        if equity_curve:
            ax2.xaxis.set_major_formatter(mdates.DateFormatter('%d.%m'))
            ax2.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, len(equity_curve)//5)))
        
        ax2.tick_params(axis='x', rotation=0, labelsize=8)
        ax2.tick_params(axis='y', labelsize=9)
        
        # Убираем границы
        ax2.spines['top'].set_visible(False)
        ax2.spines['right'].set_visible(False)
        ax2.spines['left'].set_color('#bdc3c7')
        ax2.spines['bottom'].set_color('#bdc3c7')
        
        # 3. Статистика сделок с улучшенным дизайном
        ax3 = self.figure.add_subplot(gs[1, 1])
        ax3.set_facecolor('#ffffff')
        
        buy_trades = [t for t in trades_data if t.get('type') == 'buy']
        sell_trades = [t for t in trades_data if t.get('type') == 'sell']
        
        if trades_data:
            trade_stats = ['Покупки', 'Продажи']
            trade_counts = [len(buy_trades), len(sell_trades)]
            colors = ['#2ecc71', '#e74c3c']
            
            bars = ax3.bar(trade_stats, trade_counts, color=colors, alpha=0.8, 
                          edgecolor='white', linewidth=2)
            
            # Добавляем значения на столбцы
            for bar, count in zip(bars, trade_counts):
                if count > 0:
                    height = bar.get_height()
                    ax3.text(bar.get_x() + bar.get_width()/2., height + 0.05,
                            f'{count}', ha='center', va='bottom', 
                            fontweight='bold', fontsize=11, color='#2c3e50')
        else:
            ax3.text(0.5, 0.5, 'Нет сделок', ha='center', va='center', 
                    transform=ax3.transAxes, fontsize=12, color='#7f8c8d')
        
        ax3.set_title('▲ Сделки', fontsize=12, fontweight='bold', color='#2c3e50')
        ax3.set_ylabel('Количество', fontsize=10, color='#34495e')
        ax3.tick_params(axis='y', labelsize=9)
        ax3.spines['top'].set_visible(False)
        ax3.spines['right'].set_visible(False)
        ax3.spines['left'].set_color('#bdc3c7')
        ax3.spines['bottom'].set_color('#bdc3c7')
        
        # 4. Красивая панель метрик
        ax4 = self.figure.add_subplot(gs[2, :])
        ax4.set_facecolor('#ecf0f1')
        ax4.axis('off')
        
        # Рассчитываем метрики
        initial = results.get('initial_cash', 10000)
        final = results.get('final_cash', 10000)
        total_return = ((final - initial) / initial * 100) if initial > 0 else 0
        
        # Максимальная просадка
        max_drawdown = 0
        if equity_curve:
            values = [point['value'] for point in equity_curve]
            peak = values[0]
            max_dd = 0
            for value in values:
                if value > peak:
                    peak = value
                dd = (peak - value) / peak * 100
                if dd > max_dd:
                    max_dd = dd
            max_drawdown = max_dd
        
        # Создаем красивые метрики без эмодзи
        return_color = '#27ae60' if total_return >= 0 else '#e74c3c'
        return_icon = '↗' if total_return >= 0 else '↘'
        
        metrics_text = f"""
        {return_icon} Доходность: {total_return:+.2f}%     $ P&L: ${final - initial:+,.2f}     ↓ Макс. просадка: {max_drawdown:.2f}%
        
        ⟲ Сделок: {len(trades_data)}     ⏱ Таймфрейм: {strategy.get('timeframe', 'N/A')}     ⌚ Период: {strategy.get('test_days', 'N/A')} дней
        """
        
        ax4.text(0.5, 0.5, metrics_text.strip(), ha='center', va='center',
                transform=ax4.transAxes, fontsize=11, fontweight='600',
                color='#2c3e50', bbox=dict(boxstyle="round,pad=0.5", 
                facecolor='white', alpha=0.9, edgecolor='#bdc3c7'))
        
        # Убираем общий заголовок — график выглядит чище без большой надписи
        # (специально ничего не рисуем в suptitle)
        
        # Улучшенная компоновка
        try:
            self.figure.tight_layout(rect=[0, 0, 1, 0.94])
        except:
            # Если tight_layout не работает, используем subplots_adjust
            self.figure.subplots_adjust(left=0.08, right=0.95, top=0.90, bottom=0.08, 
                                      hspace=0.4, wspace=0.3)
        
        # Обновляем canvas
        self.canvas.draw()


class BacktestWorker(QThread):
    """Поток для выполнения бэктеста"""
    
    result_ready = Signal(dict)
    error_occurred = Signal(str)
    progress_update = Signal(str)
    
    def __init__(self, description: str, api_key: str):
        super().__init__()
        self.description = description
        self.api_key = api_key
    
    def run(self):
        try:
            if not BACKTEST_AVAILABLE:
                self.error_occurred.emit("Модуль бэктестинга недоступен")
                return
            
            self.progress_update.emit("📝 Преобразование описания в JSON стратегию...")
            
            strategy = text_to_strategy_json(
                self.description,
                api_key=self.api_key,
                verbose=True
            )
            
            self.progress_update.emit(f"✅ Стратегия создана: {strategy.get('name', 'Unnamed')}")
            self.progress_update.emit("📊 Запуск бэктеста...")
            
            # Извлекаем параметры из стратегии
            symbol = strategy.get('symbol', 'SBER@MISX')
            timeframe = strategy.get('timeframe', 'H1')
            test_days = strategy.get('test_days', 30)
            
            results = run_json_strategy(
                strategy_config=strategy,
                symbol=symbol,
                timeframe=timeframe,
                days=test_days,
                initial_cash=10000,
                progress_callback=self.progress_update.emit
            )
            
            self.progress_update.emit("✅ Бэктест завершён!")
            self.result_ready.emit(results)
        
        except Exception as e:
            self.error_occurred.emit(str(e))


class TradingGUI(QMainWindow):
    """Главное окно приложения"""
    
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("Finam Trading Bot 💰")
        self.setGeometry(100, 100, 1400, 900)
        
        # Хранилище
        self.chat_history = []
        self.llm_client = None
        self.worker = None
        self.backtest_worker = None
        
        # Инициализация UI
        self.init_ui()
        
        # Инициализация клиентов
        self.init_llm_client()
        
        # Таймер автообновления
        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.refresh_portfolio_data)
        refresh_interval = config.FINAM_CONFIG.get("auto_refresh_interval", 30)
        self.refresh_timer.start(refresh_interval * 1000)
        
        # Начальное обновление
        QTimer.singleShot(1000, self.refresh_portfolio_data)
    
    def init_ui(self):
        """Инициализация интерфейса"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Вкладки
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # Вкладка 1: Торговля
        self.create_trading_tab()
        
        # Вкладка 2: Бектест
        if BACKTEST_AVAILABLE:
            self.create_backtest_tab()
        
        # Применяем тему
        self.apply_theme()
    
    def create_trading_tab(self):
        """Создание вкладки торговли"""
        trading_widget = QWidget()
        layout = QHBoxLayout(trading_widget)
        
        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter)
        
        # Левая панель - чат
        self.create_chat_panel(splitter)
        
        # Правая панель - информация
        self.create_info_panel(splitter)
        
        # Пропорции
        splitter.setSizes([700, 300])
        
        self.tabs.addTab(trading_widget, "💰 Торговля (Finam)")
    
    def create_backtest_tab(self):
        """Создание вкладки бектестинга"""
        backtest_widget = QWidget()
        layout = QVBoxLayout(backtest_widget)
        
        # Заголовок
        header = QLabel("📊 Бектест Торговых Стратегий")
        header.setFont(QFont("Segoe UI", 18, QFont.Bold))
        header.setAlignment(Qt.AlignCenter)
        layout.addWidget(header)
        
        # Описание
        desc_label = QLabel("Опишите стратегию на естественном языке")
        desc_label.setWordWrap(True)
        desc_label.setAlignment(Qt.AlignCenter)
        desc_label.setStyleSheet("color: #6c757d; margin: 10px; font-size: 13px;")
        layout.addWidget(desc_label)
        
        # Горизонтальный сплиттер
        splitter = QSplitter(Qt.Horizontal)
        layout.addWidget(splitter)
        
        # Левая панель
        left_panel = QFrame()
        left_panel.setFrameStyle(QFrame.StyledPanel)
        left_layout = QVBoxLayout(left_panel)
        
        strategy_label = QLabel("📝 Описание стратегии:")
        strategy_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        left_layout.addWidget(strategy_label)
        
        self.strategy_input = QPlainTextEdit()
        self.strategy_input.setPlaceholderText(
            "Примеры (используйте только разрешённые индикаторы):\n\n"
            "• RSI: покупай когда RSI < 30, продавай когда RSI > 70\n"
            "• EMA crossover: покупай при пересечении EMA(10) вверх EMA(20), продавай при пересечении вниз\n"
            "• Bollinger Bands: покупай когда цена ниже BB нижней, продавай когда выше BB верхней\n"
            "• MACD: покупай когда MACD_hist пересекает 0 вверх, продавай при пересечении вниз\n"
            "• ADX+MA: покупай если ADX > 20 и цена выше MA(50), продавай если цена ниже MA(50)\n\n"
            "Обязательно укажите: индикатор(ы), оператор (<, >, crosses_up/down), и пороги."
        )
        self.strategy_input.setMinimumHeight(200)
        left_layout.addWidget(self.strategy_input)
        
        # Кнопка запуска
        self.backtest_button = QPushButton("🚀 Запустить Бектест")
        self.backtest_button.setMinimumHeight(45)
        self.backtest_button.setFont(QFont("Segoe UI", 12, QFont.Bold))
        self.backtest_button.clicked.connect(self.run_backtest)
        left_layout.addWidget(self.backtest_button)

        # Аудио‑панель управления
        audio_group = QGroupBox("🔊 Аудио уведомления")
        audio_layout = QGridLayout(audio_group)
        self.audio_enable = QCheckBox("Включить звук")
        self.audio_enable.setChecked(True)
        self.audio_volume = QSlider(Qt.Horizontal)
        self.audio_volume.setMinimum(0)
        self.audio_volume.setMaximum(100)
        self.audio_volume.setValue(60)
        self.audio_volume_label = QLabel("Громкость: 60%")
        self.audio_speed = QSlider(Qt.Horizontal)
        self.audio_speed.setMinimum(50)   # 0.5x
        self.audio_speed.setMaximum(150)  # 1.5x
        self.audio_speed.setValue(100)
        self.audio_speed_label = QLabel("Скорость: 1.00x")

        self.audio_volume.valueChanged.connect(lambda v: self.audio_volume_label.setText(f"Громкость: {v}%"))
        self.audio_speed.valueChanged.connect(lambda v: self.audio_speed_label.setText(f"Скорость: {v/100:.2f}x"))

        audio_layout.addWidget(self.audio_enable, 0, 0, 1, 2)
        audio_layout.addWidget(self.audio_volume_label, 1, 0)
        audio_layout.addWidget(self.audio_volume, 1, 1)
        audio_layout.addWidget(self.audio_speed_label, 2, 0)
        audio_layout.addWidget(self.audio_speed, 2, 1)
        left_layout.addWidget(audio_group)
        
        splitter.addWidget(left_panel)
        
        # Правая панель - результаты с вкладками
        right_panel = QFrame()
        right_panel.setFrameStyle(QFrame.StyledPanel)
        right_layout = QVBoxLayout(right_panel)
        
        # Создаем вкладки для результатов
        results_tabs = QTabWidget()
        
        # Вкладка 1: Текстовые результаты
        text_results_widget = QWidget()
        text_layout = QVBoxLayout(text_results_widget)
        
        results_label = QLabel("📈 Детальные результаты:")
        results_label.setFont(QFont("Segoe UI", 12, QFont.Bold))
        text_layout.addWidget(results_label)
        
        self.backtest_results = QTextEdit()
        self.backtest_results.setReadOnly(True)
        self.backtest_results.setHtml("""
            <div style='text-align: center; padding: 50px; color: #6c757d;'>
                <h3>Ожидание запуска бэктеста...</h3>
                <p>Введите описание стратегии и нажмите "Запустить Бектест"</p>
            </div>
        """)
        text_layout.addWidget(self.backtest_results)
        
        results_tabs.addTab(text_results_widget, "📋 Результаты")
        
        # Вкладка 2: График
        self.backtest_chart = BacktestChart()
        results_tabs.addTab(self.backtest_chart, "📊 График")
        
        # Таблица доступных индикаторов (справа сверху)
        indicators_box = QGroupBox("Доступные индикаторы")
        indicators_layout = QGridLayout(indicators_box)
        indicators = [
            ("RSI", "Осциллятор 0-100: <, >"),
            ("MA / EMA", "Скользящие: <, >"),
            ("CROSSOVER", "Пересечение: crosses_up/down"),
            ("VOLUME / VOLUME_SMA", "Объём: <, >"),
            ("ATR", "Волатильность"),
            ("BB", "Полосы Боллинджера"),
            ("MACD", "Гистограмма/сигналы"),
            ("ADX", "Сила тренда")
        ]
        for i, (name, desc) in enumerate(indicators):
            indicators_layout.addWidget(QLabel(f"• {name}"), i, 0)
            lbl = QLabel(desc)
            lbl.setStyleSheet("color: #6c757d;")
            indicators_layout.addWidget(lbl, i, 1)
        indicators_box.setStyleSheet("QGroupBox { font-weight: 600; }")
        right_layout.addWidget(indicators_box)
        
        right_layout.addWidget(results_tabs)
        splitter.addWidget(right_panel)
        splitter.setSizes([500, 700])
        
        self.tabs.addTab(backtest_widget, "📊 Бектест")
    
    def create_chat_panel(self, parent):
        """Создание панели чата"""
        chat_frame = QFrame()
        chat_frame.setFrameStyle(QFrame.StyledPanel)
        layout = QVBoxLayout(chat_frame)
        
        # Заголовок
        chat_title = QLabel("💬 Торговый Чат (Finam API)")
        chat_title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        chat_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(chat_title)
        
        # Область чата
        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setHtml(self.get_welcome_message())
        layout.addWidget(self.chat_display)
        
        # Ввод
        input_layout = QHBoxLayout()
        
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("Введите команду... (например: 'цена Сбера')")
        self.message_input.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.message_input)
        
        self.send_button = QPushButton("Отправить")
        self.send_button.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_button)
        
        layout.addLayout(input_layout)

        # Аудио‑панель управления (первая вкладка)
        audio_group = QGroupBox("🔊 Аудио уведомления")
        audio_layout = QGridLayout(audio_group)
        self.audio_enable = QCheckBox("Включить звук")
        self.audio_enable.setChecked(True)
        self.audio_volume = QSlider(Qt.Horizontal)
        self.audio_volume.setMinimum(0)
        self.audio_volume.setMaximum(100)
        self.audio_volume.setValue(60)
        self.audio_volume_label = QLabel("Громкость: 60%")
        self.audio_speed = QSlider(Qt.Horizontal)
        self.audio_speed.setMinimum(50)   # 0.5x
        self.audio_speed.setMaximum(150)  # 1.5x
        self.audio_speed.setValue(100)
        self.audio_speed_label = QLabel("Скорость: 1.00x")

        self.audio_volume.valueChanged.connect(lambda v: self.audio_volume_label.setText(f"Громкость: {v}%"))
        self.audio_speed.valueChanged.connect(lambda v: self.audio_speed_label.setText(f"Скорость: {v/100:.2f}x"))

        audio_layout.addWidget(self.audio_enable, 0, 0, 1, 2)
        audio_layout.addWidget(self.audio_volume_label, 1, 0)
        audio_layout.addWidget(self.audio_volume, 1, 1)
        audio_layout.addWidget(self.audio_speed_label, 2, 0)
        audio_layout.addWidget(self.audio_speed, 2, 1)
        layout.addWidget(audio_group)
        
        parent.addWidget(chat_frame)
    
    def create_info_panel(self, parent):
        """Создание информационной панели"""
        info_frame = QFrame()
        info_frame.setFrameStyle(QFrame.StyledPanel)
        layout = QVBoxLayout(info_frame)
        
        # Заголовок
        info_title = QLabel("📊 Информация")
        info_title.setFont(QFont("Segoe UI", 14, QFont.Bold))
        info_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(info_title)
        
        # Статус подключения
        self.status_label = QLabel("● Подключение...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: #ffc107; font-weight: 600;")
        layout.addWidget(self.status_label)
        
        # Баланс
        balance_group = QGroupBox("💰 Баланс")
        balance_layout = QVBoxLayout(balance_group)
        
        self.equity_label = QLabel("Equity: Загрузка...")
        self.cash_label = QLabel("Наличные: Загрузка...")
        self.available_label = QLabel("Доступно: Загрузка...")
        self.pnl_label = QLabel("P&L: Загрузка...")
        
        for label in [self.equity_label, self.cash_label, self.available_label, self.pnl_label]:
            label.setFont(QFont("Segoe UI", 11))
            balance_layout.addWidget(label)
        
        layout.addWidget(balance_group)
        
        # Позиции
        positions_group = QGroupBox("📈 Позиции")
        positions_layout = QVBoxLayout(positions_group)
        
        self.positions_text = QTextEdit()
        self.positions_text.setReadOnly(True)
        self.positions_text.setMaximumHeight(150)
        self.positions_text.setPlaceholderText("Позиции загружаются...")
        positions_layout.addWidget(self.positions_text)
        
        layout.addWidget(positions_group)
        
        # Кнопка обновления
        refresh_button = QPushButton("🔄 Обновить данные")
        refresh_button.clicked.connect(self.refresh_portfolio_data)
        layout.addWidget(refresh_button)
        
        # Быстрые команды
        commands_group = QGroupBox("⚡ Быстрые команды")
        commands_layout = QVBoxLayout(commands_group)
        
        quick_commands = [
            ("📊 Котировка SBER", "Цена Сбербанка"),
            ("📊 Котировка GAZP", "Цена Газпрома"),
            ("💼 Мой портфель", "Мой портфель"),
            ("📋 Мои ордера", "Мои ордера"),
        ]
        
        for cmd_text, cmd_action in quick_commands:
            btn = QPushButton(cmd_text)
            btn.clicked.connect(lambda checked, action=cmd_action: self.send_quick_command(action))
            commands_layout.addWidget(btn)
        
        layout.addWidget(commands_group)
        layout.addStretch()
        
        parent.addWidget(info_frame)
    
    def get_welcome_message(self) -> str:
        """Приветственное сообщение"""
        return """
        <div style='text-align: center; padding: 30px; color: #2c3e50;'>
            <h2 style='color: #007acc; margin-bottom: 10px;'>🤖 Добро пожаловать в Finam Trading Bot!</h2>
            <p style='font-size: 14px; color: #6c757d;'>
                Управляйте своим портфелем через естественный язык<br>
                Powered by Finam TradeAPI
            </p>
            <h3 style='margin-top: 20px;'>Примеры команд:</h3>
            <ul style='text-align: left; display: inline-block;'>
                <li>Цена Сбербанка</li>
                <li>Купи 10 акций Газпрома</li>
                <li>Мой портфель</li>
                <li>Мои ордера</li>
            </ul>
        </div>
        """
    
    def init_llm_client(self):
        """Инициализация LLM клиента"""
        try:
            if not FINAM_AVAILABLE:
                raise Exception("LLMFinamClient недоступен")
            
            self.llm_client = LLMFinamClient()
            self.status_label.setText("● Подключен к Finam API")
            self.status_label.setStyleSheet("color: #28a745; font-weight: 600;")
        except Exception as e:
            self.status_label.setText(f"● Ошибка: {str(e)}")
            self.status_label.setStyleSheet("color: #dc3545; font-weight: 600;")
            QMessageBox.warning(
                self,
                "Ошибка инициализации",
                f"Не удалось подключиться к Finam API:\n{str(e)}\n\n"
                "Проверьте настройки в config.py"
            )
    
    def send_message(self):
        """Отправка сообщения"""
        message = self.message_input.text().strip()
        if not message:
            return
        
        self.message_input.clear()
        self.add_message(message, is_user=True)
        
        if self.llm_client:
            self.send_button.setEnabled(False)
            self.worker = WorkerThread(self.llm_client, message)
            self.worker.response_ready.connect(self.handle_response)
            self.worker.error_occurred.connect(self.handle_error)
            self.worker.start()
        else:
            self.add_message("Ошибка: LLM клиент не инициализирован", is_user=False)
    
    def send_quick_command(self, command: str):
        """Отправка быстрой команды"""
        self.message_input.setText(command)
        self.send_message()
    
    def handle_response(self, response: str):
        """Обработка ответа от LLM"""
        self.add_message(response, is_user=False)
        self.send_button.setEnabled(True)
        
        # Обновляем портфель после операции
        if "✅" in response:  # Успешная операция
            QTimer.singleShot(2000, self.refresh_portfolio_data)
    
    def handle_error(self, error: str):
        """Обработка ошибки"""
        self.add_message(f"Ошибка: {error}", is_user=False)
        self.send_button.setEnabled(True)
    
    def add_message(self, text: str, is_user: bool = True):
        """Добавление сообщения в чат"""
        message = ChatMessage(text, is_user)
        self.chat_history.append(message)
        self.update_chat_display()
    
    def update_chat_display(self):
        """Обновление отображения чата"""
        html = ""
        for msg in self.chat_history:
            html += msg.to_html()
        self.chat_display.setHtml(html)
        
        # Прокрутка вниз
        scrollbar = self.chat_display.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    @Slot()
    def refresh_portfolio_data(self):
        """Обновление данных портфеля"""
        if not self.llm_client:
            return
        
        try:
            # Получаем данные портфеля
            portfolio = self.llm_client.get_portfolio_data()
            
            if not portfolio.get("success", False):
                self.equity_label.setText("Equity: Недоступно")
                self.cash_label.setText("Наличные: Недоступно")
                self.available_label.setText("Доступно: Недоступно")
                self.pnl_label.setText("P&L: Недоступно")
                self.positions_text.setPlainText("Данные недоступны")
                return
            
            # Обновляем баланс
            equity = portfolio.get("equity", 0.0)
            cash = portfolio.get("cash", 0.0)
            available = portfolio.get("available_cash", 0.0)
            pnl = portfolio.get("unrealized_pnl", 0.0)
            
            self.equity_label.setText(f"Equity: {equity:,.2f}₽")
            self.cash_label.setText(f"Наличные: {cash:,.2f}₽")
            self.available_label.setText(f"Доступно: {available:,.2f}₽")
            
            pnl_color = "#28a745" if pnl >= 0 else "#dc3545"
            pnl_sign = "↑" if pnl >= 0 else "↓"
            self.pnl_label.setText(f"P&L: {pnl_sign}{abs(pnl):,.2f}₽")
            self.pnl_label.setStyleSheet(f"color: {pnl_color}; font-weight: bold;")
            
            # Обновляем позиции
            positions = portfolio.get("positions", [])
            if positions:
                pos_text = ""
                for pos in positions:
                    symbol = pos.get("symbol", "")
                    quantity = pos.get("quantity", 0)
                    current_price = pos.get("current_price", 0)
                    pos_pnl = pos.get("unrealized_pnl", 0)
                    pnl_percent = pos.get("pnl_percent", 0)
                    
                    pos_sign = "↑" if pos_pnl >= 0 else "↓"
                    pos_text += f"{symbol}: {quantity} шт. @ {current_price:.2f}₽\n"
                    pos_text += f"   P&L: {pos_sign}{abs(pos_pnl):.2f}₽ ({pnl_percent:+.2f}%)\n\n"
                
                self.positions_text.setPlainText(pos_text)
            else:
                self.positions_text.setPlainText("Позиции отсутствуют")
        
        except Exception as e:
            print(f"❌ Ошибка обновления портфеля: {e}")
    
    def run_backtest(self):
        """Запуск бэктеста"""
        if not BACKTEST_AVAILABLE:
            QMessageBox.warning(self, "Ошибка", "Модуль бэктестинга недоступен!")
            return
        
        description = self.strategy_input.toPlainText().strip()
        
        if not description:
            QMessageBox.warning(self, "Ошибка", "Введите описание стратегии!")
            return
        
        # Используем захардкоженный API ключ
        api_key = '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'
        
        self.backtest_button.setEnabled(False)
        self.backtest_button.setText("⏳ Выполняется...")
        self.backtest_results.clear()
        
        self.backtest_worker = BacktestWorker(description, api_key)
        self.backtest_worker.progress_update.connect(self.update_backtest_progress)
        self.backtest_worker.result_ready.connect(self.display_backtest_results)
        self.backtest_worker.error_occurred.connect(self.display_backtest_error)
        self.backtest_worker.start()
    
    def update_backtest_progress(self, message: str):
        """Обновление прогресса бэктеста"""
        self.backtest_results.append(message)
        # Простая аудио‑индикация ключевых событий
        if hasattr(self, 'audio_enable') and self.audio_enable.isChecked():
            try:
                if any(k in message for k in ["Покупка", "Продажа", "✅ Бэктест завершён", "Ошибка"]):
                    # Fallback: системный короткий звуковой сигнал на Windows
                    if winsound:
                        freq = 1000 if "Покупка" in message else (700 if "Продажа" in message else 800)
                        dur = int(100 * (self.audio_speed.value()/100.0)) if hasattr(self, 'audio_speed') else 100
                        winsound.Beep(freq, max(dur, 60))
            except Exception:
                pass
    
    def display_backtest_results(self, results: dict):
        """Отображение результатов бэктеста"""
        strategy = results.get('strategy', {})
        
        initial = results.get('initial_cash', 0)
        final = results.get('final_cash', 0)
        pnl = final - initial
        total_return = results.get('total_return', 0)
        
        trades = results.get('trades', {})
        total_trades = trades.get('total', {}).get('total', 0)
        
        # Получаем дополнительные данные для графика
        trades_data = results.get('trades_data', [])
        equity_curve = results.get('equity_curve', [])
        price_data = results.get('price_data')
        
        color = "#28a745" if pnl > 0 else "#dc3545"
        
        # Создаем богатый HTML отчет
        html = f"""
        <div style='padding: 20px; font-family: Segoe UI; line-height: 1.6;'>
            <h2 style='color: #007acc; margin-bottom: 10px;'>📊 {strategy.get('name', 'Unnamed Strategy')}</h2>
            <p style='color: #6c757d; font-style: italic; margin-bottom: 20px;'>{strategy.get('description', '')}</p>
            
            <div style='background: #f8f9fa; padding: 15px; border-radius: 8px; margin-bottom: 20px;'>
                <h3 style='color: #495057; margin-top: 0;'>📋 Параметры стратегии:</h3>
                <p><b>🎯 Тикер:</b> {strategy.get('symbol', 'N/A')}</p>
                <p><b>⏰ Таймфрейм:</b> {strategy.get('timeframe', 'N/A')}</p>
                <p><b>📅 Период тестирования:</b> {strategy.get('test_days', 'N/A')} дней</p>
                <p><b>📊 Баров данных:</b> {results.get('total_bars', 'N/A')}</p>
            </div>
            
            <div style='background: {color}15; padding: 15px; border-radius: 8px; border-left: 4px solid {color}; margin-bottom: 20px;'>
                <h3 style='color: {color}; margin-top: 0;'>💰 Финансовые результаты:</h3>
                <p><b>Начальный капитал:</b> ${initial:,.2f}</p>
                <p><b>Конечный капитал:</b> ${final:,.2f}</p>
                <p style='color: {color}; font-weight: bold; font-size: 18px;'><b>P&L:</b> ${pnl:,.2f} ({total_return:.2f}%)</p>
            </div>
            
            <div style='background: #e3f2fd; padding: 15px; border-radius: 8px; margin-bottom: 20px;'>
                <h3 style='color: #1976d2; margin-top: 0;'>📈 Статистика торговли:</h3>
                <p><b>Всего сделок:</b> {total_trades}</p>
                <p><b>Покупок:</b> {len([t for t in trades_data if t.get('type') == 'buy'])}</p>
                <p><b>Продаж:</b> {len([t for t in trades_data if t.get('type') == 'sell'])}</p>
                
                {self._generate_trades_table(trades_data) if trades_data else '<p><i>Детали сделок недоступны</i></p>'}
            </div>
            
            <div style='background: #f3e5f5; padding: 15px; border-radius: 8px;'>
                <h3 style='color: #7b1fa2; margin-top: 0;'>🎯 Рекомендации:</h3>
                {self._generate_recommendations(results)}
            </div>
        </div>
        """
        
        self.backtest_results.setHtml(html)
        
        # Обновляем график
        if hasattr(self, 'backtest_chart'):
            self.backtest_chart.plot_backtest_results(results, price_data)
        
        self.backtest_button.setEnabled(True)
        self.backtest_button.setText("🚀 Запустить Бектест")
    
    def _generate_trades_table(self, trades_data: list) -> str:
        """Генерирует HTML таблицу сделок"""
        if not trades_data:
            return "<p><i>Сделки не найдены</i></p>"
        
        html = """
        <table style='width: 100%; border-collapse: collapse; margin-top: 10px;'>
            <tr style='background: #f5f5f5;'>
                <th style='padding: 8px; border: 1px solid #ddd; text-align: left;'>Время</th>
                <th style='padding: 8px; border: 1px solid #ddd; text-align: left;'>Тип</th>
                <th style='padding: 8px; border: 1px solid #ddd; text-align: right;'>Цена</th>
                <th style='padding: 8px; border: 1px solid #ddd; text-align: right;'>Размер</th>
            </tr>
        """
        
        for trade in trades_data[:10]:  # Показываем только первые 10 сделок
            trade_type = trade.get('type', 'unknown')
            color = '#28a745' if trade_type == 'buy' else '#dc3545'
            icon = '🟢' if trade_type == 'buy' else '🔴'
            
            html += f"""
            <tr>
                <td style='padding: 8px; border: 1px solid #ddd;'>{trade.get('datetime', 'N/A')}</td>
                <td style='padding: 8px; border: 1px solid #ddd; color: {color};'>{icon} {trade_type.upper()}</td>
                <td style='padding: 8px; border: 1px solid #ddd; text-align: right;'>${trade.get('price', 0):.2f}</td>
                <td style='padding: 8px; border: 1px solid #ddd; text-align: right;'>{trade.get('size', 0)}</td>
            </tr>
            """
        
        if len(trades_data) > 10:
            html += f"<tr><td colspan='4' style='padding: 8px; text-align: center; font-style: italic;'>... и еще {len(trades_data) - 10} сделок</td></tr>"
        
        html += "</table>"
        return html
    
    def _generate_recommendations(self, results: dict) -> str:
        """Генерирует рекомендации на основе результатов"""
        pnl = results.get('final_cash', 0) - results.get('initial_cash', 0)
        total_return = results.get('total_return', 0)
        trades_count = len(results.get('trades_data', []))
        
        recommendations = []
        
        if total_return > 5:
            recommendations.append("✅ <b>Отличный результат!</b> Стратегия показывает хорошую доходность.")
        elif total_return > 0:
            recommendations.append("🟡 <b>Положительный результат.</b> Можно попробовать оптимизировать параметры.")
        else:
            recommendations.append("🔴 <b>Убыточная стратегия.</b> Рекомендуется пересмотреть логику.")
        
        if trades_count == 0:
            recommendations.append("⚠️ <b>Нет сделок.</b> Возможно, условия слишком строгие.")
        elif trades_count < 5:
            recommendations.append("📊 <b>Мало сделок.</b> Рассмотрите более активные параметры.")
        
        if abs(total_return) < 1:
            recommendations.append("📈 <b>Низкая волатильность.</b> Попробуйте другой таймфрейм или инструмент.")
        
        return "<br>".join([f"<p style='margin: 5px 0;'>{rec}</p>" for rec in recommendations])
    
    def display_backtest_error(self, error: str):
        """Отображение ошибки бэктеста"""
        self.backtest_results.setHtml(f"""
            <div style='padding: 20px; color: #dc3545;'>
                <h3>❌ Ошибка</h3>
                <p>{error}</p>
            </div>
        """)
        self.backtest_button.setEnabled(True)
        self.backtest_button.setText("🚀 Запустить Бектест")
    
    def apply_theme(self):
        """Применение темы"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QFrame {
                background-color: white;
                border-radius: 8px;
            }
            QPushButton {
                background-color: #007acc;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #005a9e;
            }
            QPushButton:pressed {
                background-color: #004578;
            }
            QLineEdit, QTextEdit, QPlainTextEdit {
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 8px;
                font-size: 13px;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #dee2e6;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Finam Trading Bot")
    
    window = TradingGUI()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
