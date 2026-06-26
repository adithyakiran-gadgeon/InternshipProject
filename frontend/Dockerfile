# ---- Build stage ----
# Debian-based (node:20-slim), not alpine: avoids the Alpine OpenSSL
# "ossl_gcm_stream_update: cipher operation failed" error during npm install.
FROM node:20-slim AS builder
WORKDIR /app
# Workaround for OpenSSL 3 "ossl_gcm_stream_update: cipher operation failed":
# disable the buggy AES-GCM (AVX-512) CPU path that fails on some VMs/hosts.
ENV OPENSSL_ia32cap=~0x200000000000000
COPY package*.json ./
# tolerate transient registry TLS/network hiccups
RUN npm config set fetch-retries 5 \
 && npm config set fetch-retry-maxtimeout 120000 \
 && npm install
COPY . .
RUN npm run build

# ---- Serve stage ----
FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
