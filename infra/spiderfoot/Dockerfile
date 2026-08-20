# Espelho público da imagem oficial Python, usado apenas porque o registro
# padrão do Docker retornou 401 neste ambiente Windows.
FROM mirror.gcr.io/library/python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SPIDERFOOT_DATA=/var/lib/spiderfoot

WORKDIR /opt/spiderfoot
COPY spiderfoot/ /opt/spiderfoot/

RUN sed 's/pyyaml>=5.4.1,<6/pyyaml>=6.0.2,<7/' requirements.txt > /tmp/requirements-container.txt \
    && pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /tmp/requirements-container.txt \
    && useradd --system --uid 10001 --create-home spiderfoot \
    && mkdir -p /var/lib/spiderfoot \
    && chown -R spiderfoot:spiderfoot /opt/spiderfoot /var/lib/spiderfoot

USER spiderfoot
EXPOSE 5001

CMD ["python", "sf.py", "-l", "0.0.0.0:5001"]
