@echo off
rem Abre la interfaz y la lectura de especialistas a internet con un tunel de Cloudflare.
rem La direccion https://....trycloudflare.com sale en esta ventana y CAMBIA cada vez que se abre.
rem Puede tardar varios minutos en funcionar: no la cierres antes.
rem Mientras se use: PC encendido, sin suspension y las dos ventanas abiertas. Al cerrarlas se corta el acceso.
cd /d "%~dp0..\.."
call npm --prefix app\frontend run build || (pause & exit /b 1)
start "Servidor de la interfaz" .venv_gpu\Scripts\python.exe -m uvicorn app.backend.main:app --port 8000
"%ProgramFiles(x86)%\cloudflared\cloudflared.exe" tunnel --url http://localhost:8000
pause
