FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY compliance.py .
COPY creator creator
COPY web web
RUN useradd -u 10001 -m creator && mkdir /app/data && chown creator /app/data
USER creator
ENV DATA_DIR=/app/data PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["uvicorn","creator.api:app","--host","0.0.0.0","--port","8000"]
