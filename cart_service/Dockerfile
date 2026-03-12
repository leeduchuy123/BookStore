FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8006

CMD ["gunicorn", "cart_service.wsgi:application", "--bind", "0.0.0.0:8006", "--workers", "2"]
