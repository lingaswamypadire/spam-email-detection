FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NLTK_DATA=/usr/local/share/nltk_data

WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt \
    && python -m nltk.downloader -d /usr/local/share/nltk_data stopwords wordnet punkt punkt_tab omw-1.4

COPY backend /app/backend
COPY ml/__init__.py /app/ml/__init__.py
COPY ml/preprocessing.py /app/ml/preprocessing.py
COPY ml/saved_models /app/ml/saved_models

RUN mkdir -p /app/backend/data

EXPOSE 8000

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
