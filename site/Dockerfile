FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PYTHONUNBUFFERED=1 PYTHONUTF8=1 DATA_DIR=/var/data
RUN mkdir -p /var/data
EXPOSE 8000
CMD ["python", "server.py"]
