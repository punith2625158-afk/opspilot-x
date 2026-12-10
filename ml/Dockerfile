FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY classifier.py service.py ./ml/
USER 10001:10001
EXPOSE 8001
CMD ["python", "-m", "uvicorn", "ml.service:app", "--host", "0.0.0.0", "--port", "8001", "--limit-concurrency", "8"]
