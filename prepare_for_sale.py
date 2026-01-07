"""
Скрипт для автоматической подготовки продукта к продаже на Gumroad
Создает ZIP архив со всеми необходимыми файлами
"""
import os
import shutil
import zipfile
from pathlib import Path
from datetime import datetime

def create_sale_package():
    """Создает ZIP архив для продажи"""
    
    # Директория проекта
    project_dir = Path(".")
    output_dir = Path("for_sale")
    output_dir.mkdir(exist_ok=True)
    
    # Файлы для включения
    files_to_include = [
        "main.py",
        "requirements.txt",
        "README.md",
        "DEPLOYMENT.md",
        "EXAMPLES.md",
        "Dockerfile",
        "docker-compose.yml",
        "env.example",
        "LICENSE",
        ".gitignore",
        "TESTING.md",
        "IMPROVEMENTS.md",
    ]
    
    # Директории для включения (если нужны)
    dirs_to_include = []
    
    # Исключения
    exclude_patterns = [
        "__pycache__",
        ".pytest_cache",
        ".git",
        "logs.json",
        ".env",
        "for_sale",
        "node_modules",
        "*.pyc",
        "*.pyo",
        ".DS_Store",
        "Thumbs.db",
    ]
    
    # Создаем временную директорию
    temp_dir = output_dir / "log_analyzer_package"
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
    temp_dir.mkdir()
    
    print("📦 Создание пакета для продажи...")
    print(f"📁 Временная директория: {temp_dir}")
    
    # Копируем файлы
    copied_files = []
    for file_name in files_to_include:
        source = project_dir / file_name
        if source.exists():
            dest = temp_dir / file_name
            shutil.copy2(source, dest)
            copied_files.append(file_name)
            print(f"  ✅ {file_name}")
        else:
            print(f"  ⚠️  {file_name} не найден")
    
    # Создаем README для покупателя
    buyer_readme = temp_dir / "README_FOR_BUYERS.md"
    buyer_readme.write_text("""
# 🎉 Спасибо за покупку Log Analyzer!

## 📦 Что входит в пакет

Этот архив содержит полный исходный код системы мониторинга логов Log Analyzer.

### Основные файлы:
- `main.py` - главный файл приложения
- `requirements.txt` - зависимости Python
- `README.md` - полная документация
- `DEPLOYMENT.md` - руководство по развертыванию
- `EXAMPLES.md` - примеры использования
- `TESTING.md` - руководство по тестированию

### Конфигурация:
- `Dockerfile` - для создания Docker образа
- `docker-compose.yml` - для быстрого развертывания
- `env.example` - пример конфигурации

### Документация:
- `IMPROVEMENTS.md` - список всех улучшений версии 2.0
- `LICENSE` - MIT лицензия

## 🚀 Быстрый старт

1. Распакуйте архив
2. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
3. Скопируйте `env.example` в `.env` и настройте
4. Запустите:
   ```bash
   uvicorn main:app --reload
   ```
5. Откройте http://localhost:8000/docs

## 📚 Документация

Полная документация находится в файлах:
- `README.md` - общее описание
- `DEPLOYMENT.md` - развертывание
- `EXAMPLES.md` - примеры кода

## 🆘 Поддержка

Если у вас возникли вопросы:
1. Проверьте документацию
2. Посмотрите примеры в `EXAMPLES.md`
3. Свяжитесь с поддержкой через Gumroad

## 📝 Лицензия

Этот продукт распространяется под лицензией MIT.
Вы можете использовать, изменять и распространять код.

---

**Успешного использования! 🚀**
""", encoding="utf-8")
    print(f"  ✅ README_FOR_BUYERS.md создан")
    
    # Создаем ZIP архив
    zip_filename = output_dir / f"log_analyzer_v2.0_{datetime.now().strftime('%Y%m%d')}.zip"
    
    print(f"\n📦 Создание ZIP архива: {zip_filename.name}")
    
    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(temp_dir):
            # Исключаем ненужные директории
            dirs[:] = [d for d in dirs if not any(pattern in d for pattern in exclude_patterns)]
            
            for file in files:
                file_path = Path(root) / file
                
                # Проверяем исключения
                if any(pattern in file for pattern in exclude_patterns):
                    continue
                
                # Относительный путь в архиве
                arcname = file_path.relative_to(temp_dir)
                zipf.write(file_path, arcname)
                print(f"  ✅ Добавлен: {arcname}")
    
    # Удаляем временную директорию
    shutil.rmtree(temp_dir)
    
    # Размер файла
    size_mb = zip_filename.stat().st_size / (1024 * 1024)
    
    print(f"\n✅ Готово!")
    print(f"📦 Архив создан: {zip_filename}")
    print(f"📊 Размер: {size_mb:.2f} MB")
    print(f"📁 Расположение: {zip_filename.absolute()}")
    print(f"\n🎯 Следующий шаг: Загрузите этот файл на Gumroad!")
    
    return zip_filename

if __name__ == "__main__":
    try:
        zip_file = create_sale_package()
        print(f"\n✨ Успешно! Файл готов к загрузке: {zip_file.name}")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

