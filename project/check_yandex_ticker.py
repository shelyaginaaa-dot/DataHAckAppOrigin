#!/usr/bin/env python3
"""
Проверка тикера Яндекса
"""

import sys
import os
import logging

sys.path.insert(0, os.path.dirname(__file__))

try:
    from pass_ import set_env_variables
    set_env_variables()
except:
    pass

from finam_api_integration import FinamAPIIntegration, create_integration_from_config

logging.basicConfig(level=logging.WARNING)

def check_yandex():
    print("🔍 ПОИСК ЯНДЕКСА В СПИСКЕ ИНСТРУМЕНТОВ")
    print("=" * 50)
    
    integration = create_integration_from_config()
    if not integration:
        print("❌ Не удалось создать интеграцию")
        return
    
    # Ищем все варианты Яндекса
    search_terms = ["YNDX", "YANDEX", "Яндекс", "яндекс"]
    
    for term in search_terms:
        print(f"\n🔍 Поиск: '{term}'")
        result = integration.search_assets(term, limit=10)
        
        if result.get("success", False):
            assets = result.get("assets", [])
            if assets:
                print(f"✅ Найдено {len(assets)} инструментов:")
                for asset in assets:
                    symbol = asset.get("symbol", "N/A")
                    name = asset.get("name", "N/A")
                    asset_type = asset.get("type", "N/A")
                    print(f"   • {symbol}: {name} ({asset_type})")
            else:
                print(f"❌ Ничего не найдено")
        else:
            print(f"❌ Ошибка поиска: {result.get('error', 'Unknown')}")

if __name__ == "__main__":
    check_yandex()