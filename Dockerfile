FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 AYAVI_DATA=/var/lib/ayavi AYAVI_PORT=3000
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && useradd --system --uid 10001 ayavi \
    && install -d -m 0700 -o ayavi -g ayavi /var/lib/ayavi
COPY --chown=ayavi:ayavi *.py *.html *.js style.css supabase-root-ca.crt ./
COPY --chown=ayavi:ayavi assets ./assets
USER ayavi
VOLUME ["/var/lib/ayavi"]
EXPOSE 3000
CMD ["python","server.py"]
