FROM node:22-alpine
RUN apk add --no-cache iproute2 zabbix-agent2
WORKDIR /app
COPY package.json ./
RUN npm install --omit=dev
COPY server.js ./
CMD ["node","server.js"]
