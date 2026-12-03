@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto erro
.venv\Scripts\python.exe -m streamlit run app.py
exit /b
:erro
 echo Falha na instalacao. Confira Python e conexao.
 pause
