"""
MCP-сервер (backend-заглушка) для торгового бота
Реализован на FastAPI с методами для работы с рынком
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
import random
import uvicorn
from datetime import datetime

app = FastAPI(title="Trading MCP Server", version="1.0.0")

# Модели данных
class OrderRequest(BaseModel):
    symbol: str
    side: str  # "buy" или "sell"
    qty: float

class OrderResponse(BaseModel):
    order_id: str
    symbol: str
    side: str
    qty: float
    price: float
    status: str
    timestamp: str

class MarketData(BaseModel):
    symbol: str
    price: float
    timestamp: str

class AccountInfo(BaseModel):
    balance: float
    currency: str
    timestamp: str

# Заглушки данных
fake_prices = {
    "BTC": 45000.0,
    "ETH": 3000.0,
    "USDT": 1.0,
    "RUB": 0.01
}

account_balance = 100000.0  # RUB
order_counter = 0

@app.get("/")
async def root():
    """Корневой эндпоинт"""
    return {"message": "Trading MCP Server is running", "version": "1.0.0"}

@app.get("/market_data/{symbol}", response_model=MarketData)
async def get_market_data(symbol: str):
    """Получить рыночные данные по символу"""
    symbol_upper = symbol.upper()
    
    if symbol_upper not in fake_prices:
        raise HTTPException(status_code=404, detail=f"Symbol {symbol} not found")
    
    # Добавляем случайное изменение цены ±2%
    base_price = fake_prices[symbol_upper]
    change_percent = random.uniform(-0.02, 0.02)
    current_price = base_price * (1 + change_percent)
    
    return MarketData(
        symbol=symbol_upper,
        price=round(current_price, 2),
        timestamp=datetime.now().isoformat()
    )

@app.post("/place_order", response_model=OrderResponse)
async def place_order(order: OrderRequest):
    """Разместить ордер"""
    global order_counter
    
    symbol_upper = order.symbol.upper()
    side = order.side.lower()
    
    if side not in ["buy", "sell"]:
        raise HTTPException(status_code=400, detail="Side must be 'buy' or 'sell'")
    
    if symbol_upper not in fake_prices:
        raise HTTPException(status_code=404, detail=f"Symbol {symbol_upper} not found")
    
    if order.qty <= 0:
        raise HTTPException(status_code=400, detail="Quantity must be positive")
    
    # Получаем текущую цену
    base_price = fake_prices[symbol_upper]
    change_percent = random.uniform(-0.02, 0.02)
    current_price = base_price * (1 + change_percent)
    
    # Генерируем ID ордера
    order_counter += 1
    order_id = f"ORD_{order_counter:06d}"
    
    # Симулируем статус ордера
    status = random.choice(["filled", "pending", "partial"])
    
    return OrderResponse(
        order_id=order_id,
        symbol=symbol_upper,
        side=side,
        qty=order.qty,
        price=round(current_price, 2),
        status=status,
        timestamp=datetime.now().isoformat()
    )

@app.get("/account", response_model=AccountInfo)
async def get_account():
    """Получить информацию об аккаунте"""
    return AccountInfo(
        balance=account_balance,
        currency="RUB",
        timestamp=datetime.now().isoformat()
    )

@app.get("/health")
async def health_check():
    """Проверка здоровья сервера"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)