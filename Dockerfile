FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn
COPY app.py matcher.py ./
COPY templates ./templates
RUN useradd --create-home appuser && mkdir /data && chown appuser /data
USER appuser
ENV DB_PATH=/data/tracker.db
ENV UPLOAD_DIR=/data/uploads
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
