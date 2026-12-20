FROM node:24-bookworm-slim
WORKDIR /opt/poker
COPY package.json pnpm-lock.yaml ./
RUN npm install --global pnpm@11.25.0 --ignore-scripts && \
    pnpm install --frozen-lockfile --ignore-scripts --node-linker=hoisted && \
    node -e "if (require('webppl/package.json').version !== '0.9.15') process.exit(1)"
USER node
WORKDIR /tmp
ENTRYPOINT ["sh", "-c", "set -e; ulimit -f 1024; cat > task.wppl; timeout -k 2 60 node /opt/poker/node_modules/webppl/webppl task.wppl >out 2>err || { rc=$?; head -c 8192 err >&2; echo >&2; head -c 8192 out >&2; exit $rc; }; head -c 65537 out"]
