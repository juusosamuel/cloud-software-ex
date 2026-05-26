FROM alpine:3.22

ENV PORT=3000

RUN apk add --no-cache \
    nodejs~=22.16.0 \
    npm~=11.3.0 \
    postgresql17 \
    postgresql17-client \
    su-exec

WORKDIR /app

COPY package*.json ./
RUN npm install


RUN mkdir -p /var/lib/postgresql/data /run/postgresql && \
    chown -R postgres:postgres /var/lib/postgresql /run/postgresql && \
    su-exec postgres initdb -D /var/lib/postgresql/data && \
    echo "local   all             all                                     trust" > /var/lib/postgresql/data/pg_hba.conf && \
    echo "host    all             all             127.0.0.1/32            trust" >> /var/lib/postgresql/data/pg_hba.conf && \
    echo "host    all             all             ::1/128                 trust" >> /var/lib/postgresql/data/pg_hba.conf


COPY . .

HEALTHCHECK --interval=5s --timeout=5s --retries=5 \
  CMD su-exec postgres pg_isready -U postgres -h localhost || exit 1

EXPOSE ${PORT}

CMD ["/bin/sh", "-c", "set -e; echo 'Starting PostgreSQL...'; su-exec postgres pg_ctl -D /var/lib/postgresql/data -l /var/lib/postgresql/logfile start; echo 'Waiting for PostgreSQL...'; until su-exec postgres pg_isready -U postgres -h localhost; do sleep 1; done; echo 'PostgreSQL is ready.'; echo 'Creating database...'; su-exec postgres createdb testapp; echo 'Database created.'; npm run migrate; echo 'Migrations are done.'; node index.js"]