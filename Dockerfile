FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY serve_model_api.py flight_price_model2.pkl ./

EXPOSE 8000

CMD [ "sh", "-c", "uvicorn serve_model_api:app --host 0.0.0.0 --port ${PORT:-8000}" ]