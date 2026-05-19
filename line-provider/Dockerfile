FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY line-provider/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY proto /proto
COPY line-provider/app /app/app

RUN python -m grpc_tools.protoc \
    -I/proto \
    --python_out=/app/app/generated \
    --grpc_python_out=/app/app/generated \
    /proto/line_provider.proto \
    && sed -i 's/^import line_provider_pb2/from app.generated import line_provider_pb2/' /app/app/generated/line_provider_pb2_grpc.py

EXPOSE 8001 50051

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
