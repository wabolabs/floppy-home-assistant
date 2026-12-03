FROM node:20-alpine
WORKDIR /app
COPY e2e/ha/mock/server.mjs .
EXPOSE 8787
CMD ["node", "server.mjs"]
