FROM node:20-slim AS client
WORKDIR /app/client
COPY client/package*.json ./
RUN npm install
COPY client ./
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY server ./server
COPY --from=client /app/client/dist ./client/dist
ENV PORT=7860 DB_PATH=/tmp/weather.db
EXPOSE 7860
CMD ["python", "server/main.py"]
