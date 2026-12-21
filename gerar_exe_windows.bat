@echo off
REM ==========================================================
REM  Gera o aplicativo "GBMA Seguros" para Windows.
REM  Requisito: Python 3.11 ou mais novo instalado (python.org).
REM  Resultado: dist\GBMA Seguros\GBMA Seguros.exe
REM ==========================================================
cd /d "%~dp0"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller || goto erro
python -m PyInstaller --noconfirm --clean --windowed --name "GBMA Seguros" ^
  --add-data "config;config" --collect-data docx iniciar.py || goto erro
REM Copia as listas de CNAE para ao lado do .exe (a equipe pode editar)
xcopy /E /I /Y config "dist\GBMA Seguros\config" >nul
echo.
echo Pronto: dist\GBMA Seguros\GBMA Seguros.exe
pause
exit /b 0
:erro
echo.
echo Ocorreu um erro. Veja as mensagens acima.
pause
exit /b 1
