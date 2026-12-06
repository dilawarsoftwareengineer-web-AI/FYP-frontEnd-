# VentureBridge frontend (Next.js). Uses standalone output when next.config sets output:'standalone';
# otherwise falls back to `next start` with node_modules.
FROM node:20-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:20-alpine AS build
WORKDIR /app
ARG NEXT_PUBLIC_API_URL=http://localhost:8000
ENV NEXT_PUBLIC_API_URL=$NEXT_PUBLIC_API_URL NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build \
 && mkdir -p /out \
 && if [ -d .next/standalone ]; then \
      cp -r .next/standalone/. /out/ && mkdir -p /out/.next && cp -r .next/static /out/.next/static && cp -r public /out/public && echo standalone > /out/.mode; \
    else \
      cp -r .next package.json package-lock.json public next.config.ts node_modules /out/ && echo start > /out/.mode; \
    fi

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 HOSTNAME=0.0.0.0
RUN addgroup -S nodejs -g 1001 && adduser -S nextjs -u 1001 -G nodejs
COPY --from=build --chown=nextjs:nodejs /out ./
USER nextjs
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD wget -qO- http://127.0.0.1:3000/ >/dev/null || exit 1
CMD ["sh", "-c", "if [ \"$(cat .mode)\" = standalone ]; then exec node server.js; else exec node_modules/.bin/next start -p 3000; fi"]
