FROM mcr.microsoft.com/playwright:v1.65.2-noble

WORKDIR /work
COPY e2e/ha/package.json e2e/ha/package-lock.json ./
RUN npm ci
COPY e2e/ha/onboard.mjs e2e/ha/playwright.config.mjs ./
COPY e2e/ha/tests ./tests
RUN mkdir -p /work/artifacts

CMD ["sh", "-c", "node onboard.mjs && npx playwright test"]
