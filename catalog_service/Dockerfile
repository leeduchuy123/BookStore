FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8004
CMD ["gunicorn", "catalog_service.wsgi:application", "--bind", "0.0.0.0:8004", "--workers", "2"]
