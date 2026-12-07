FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --create-home devlab && mkdir -p /data && chown devlab /data
COPY server.py index.html style.css app.js curriculum.json weeks.json web.json auto.json ops.json professional.json ai.json knowledge.json final_projects.json ./
COPY practice_kits ./practice_kits
COPY week_labs ./week_labs
COPY coursebooks ./coursebooks
ENV DEVLAB_DB=/data/devlab.sqlite3
USER devlab
VOLUME /data
EXPOSE 8000
CMD ["gunicorn","--bind","0.0.0.0:8000","--workers","2","--threads","4","server:application"]
