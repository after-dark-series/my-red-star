FROM node:24-alpine

RUN apk add --no-cache python3 py3-pillow py3-yaml

WORKDIR /app

COPY package.json ./
COPY server.mjs ./
COPY public ./public

ENV HOST=0.0.0.0
ENV PORT=4180
ENV MARKER_PYTHON=/usr/bin/python3
ENV MARKER_CODE_ROOT=/repo

EXPOSE 4180

CMD ["npm", "start"]
