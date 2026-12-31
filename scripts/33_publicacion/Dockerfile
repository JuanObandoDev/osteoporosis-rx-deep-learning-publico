# Interfaz, API y pipeline en un solo servicio de Cloud Run, sin GPU. Lo arma armar_paquete.py.
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR=/tmp LECTURA_DIR=/tmp/lectura
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir torch==2.11.0 torchvision==0.26.0 --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --no-create-home servicio
USER servicio
CMD ["sh", "-c", "exec uvicorn app.backend.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
