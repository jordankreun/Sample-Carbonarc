FROM node:20-alpine

WORKDIR /app

# Install from the lockfile first so code edits don't bust the npm cache layer.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

EXPOSE 3000

# Vite dev server (DECISIONS D-4). VITE_API_URL is read at runtime by the dev
# server, so the API address comes from docker-compose, not the image.
CMD ["npm", "run", "dev"]
