@echo off
chcp 65001 >nul
echo Проверка виртуального окружения...
if not exist venv (
    echo Создание виртуального окружения...
    python -m venv venv
    call venv\Scripts\activate
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate
)
echo Запуск приложения...
streamlit run streamlit_app.py --server.headless true --browser.gatherUsageStats false
pause