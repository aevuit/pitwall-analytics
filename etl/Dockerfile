FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY etl/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY common/ common/
COPY db/ db/
COPY etl/ etl/
CMD ["python", "-m", "etl.load"]
