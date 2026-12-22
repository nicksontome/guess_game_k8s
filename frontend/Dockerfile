ARG NODE_VERSION=18-alpine
ARG NGINX_VERSION=1.27-alpine

# ---- Stage 1: build do React ----
FROM node:${NODE_VERSION} AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY public ./public
COPY src ./src
COPY tsconfig.json ./
# URL do backend vista pelo navegador: caminho relativo, o NGINX faz o proxy
ENV REACT_APP_BACKEND_URL=/api
RUN npm run build

# ---- Stage 2: NGINX serve o front e faz proxy reverso ----
FROM nginx:${NGINX_VERSION}
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/build /usr/share/nginx/html
EXPOSE 80
