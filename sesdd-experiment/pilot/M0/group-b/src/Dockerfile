FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
# SEC-008: pin exact versions from allow-list.
# For production add --require-hashes after regenerating requirements.txt
# with pip-compile --generate-hashes.
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ /app/src/
# Run as non-root user
RUN adduser --disabled-password --gecos "" appuser
USER appuser
EXPOSE 8000
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
