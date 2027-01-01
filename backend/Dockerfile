FROM python:3.11-slim
WORKDIR /srv
ARG INSTALL_VOICE=true
COPY requirements.txt requirements-voice.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && if [ "$INSTALL_VOICE" = "true" ]; then pip install --no-cache-dir -r requirements-voice.txt; fi
COPY backend ./backend
COPY knowledge_base ./knowledge_base
COPY data ./data
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]