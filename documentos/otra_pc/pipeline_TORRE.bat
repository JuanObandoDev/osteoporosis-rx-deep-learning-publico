@echo off
REM Pipeline de tres capas en TORRE (seccion 9 de LEEME_otra_pc.md). Una capa a la vez: pipeline_TORRE.bat 1, luego 2, luego 3.
REM Se puede interrumpir y volver a lanzar: cada notebook continua donde quedo.
REM Uso: pipeline_TORRE.bat 1   (el numero es la capa; sin numero corre 1 2 3 seguidas)
setlocal
set PY=C:\tesis_venv\Scripts\python
set CODIGO=G:\Mi unidad\tesis_modelos\codigo
if not "%TESIS_DRIVE%"=="" set CODIGO=%TESIS_DRIVE%\tesis_modelos\codigo
cd /d "%CODIGO%" || (echo No se encontro %CODIGO% & exit /b 1)
set CAPAS=%*
if "%CAPAS%"=="" set CAPAS=1 2 3

for %%c in (%CAPAS%) do (
    call :capa %%c || exit /b 1
)
echo Listo.
endlocal
exit /b 0

:capa
if "%1"=="1" set NB=capa1Anomalia
if "%1"=="2" set NB=capa2Region
if "%1"=="3" set NB=capa3Hallazgo
echo === Capa %1: %NB% ===
%PY% -m jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 --ExecutePreprocessor.kernel_name=python3 --output %NB%_TORRE.ipynb %NB%.ipynb
if errorlevel 1 (echo La capa %1 fallo: revisar %NB%_TORRE.ipynb & exit /b 1)
echo === Copia de los pesos de la capa %1 a Drive ===
robocopy "%USERPROFILE%\tesis_datos\pipeline_pesos\capa%1" "%CODIGO%\..\pipeline\capa%1_pesos" *.pt /S /NFL /NDL /NJH
if %errorlevel% geq 8 (echo Fallo la copia de pesos de la capa %1 & exit /b 1)
exit /b 0
