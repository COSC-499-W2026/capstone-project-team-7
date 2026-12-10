FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-ocr.txt .
RUN pip install --no-cache-dir -r requirements-ocr.txt
# Download the OCR models into the image so photo checks work offline; if this fails they download on first use.
ENV PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True
COPY utils/ocr.py utils/ocr.py
RUN python -c "from utils.ocr import _get_engine; _get_engine()" || echo "OCR models not downloaded; they will download on first use."
COPY . .
EXPOSE 8000
CMD ["sh", "-c", "python startup.py && exec uvicorn main:app --host 0.0.0.0 --port 8000"]