FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends libseccomp2 libreoffice-writer libreoffice-calc libreoffice-impress fonts-liberation ffmpeg tesseract-ocr tesseract-ocr-eng && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home forma
WORKDIR /app
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/server.py backend/gateway.py backend/worker.py backend/
COPY index.html verify.py ./
USER forma
CMD ["python", "backend/server.py", "--container"]
