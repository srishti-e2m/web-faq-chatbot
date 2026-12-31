FROM node:22-alpine AS build
WORKDIR /site
COPY . .
RUN node build.mjs
FROM nginx:alpine
COPY --from=build /site/dist /usr/share/nginx/html
