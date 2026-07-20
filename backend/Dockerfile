FROM python:3.13-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN addgroup --system tms && adduser --system --ingroup tms tms
COPY pyproject.toml ./
RUN pip install --no-cache-dir .
COPY . .
RUN chown -R tms:tms /app
USER tms
EXPOSE 8000
CMD ["uvicorn", "config.asgi:application", "--host", "0.0.0.0", "--port", "8000"]

