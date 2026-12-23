FROM redis:6.2.17-alpine3.21 AS redis
COPY ./stormpiper/redis.conf /redis.conf
CMD ["redis-server", "/redis.conf"]


FROM postgis/postgis:18-3.6 AS postgis


FROM node:26.15-trixie AS build-frontend
WORKDIR /app
COPY ./stormpiper/stormpiper/spa/package*.json /app/
RUN npm ci
COPY ./stormpiper/stormpiper/spa /app/
RUN npm run build


FROM python:3.14.11-slim-trixie AS core-runtime
RUN apt-get update -y \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /stormpiper
ENV PYTHONPATH=/stormpiper
ENV PATH=/opt/venv/bin:$PATH
ENV PYTHONDONTWRITEBYTECODE=1


FROM core-runtime AS base-app
COPY ./stormpiper/scripts /
COPY ./stormpiper/alembic.ini /stormpiper/alembic.ini
COPY ./stormpiper/prestart.sh /stormpiper/prestart.sh
COPY ./stormpiper/alembic /stormpiper/alembic
COPY ./stormpiper/stormpiper /stormpiper/stormpiper
COPY --from=build-frontend /app/build /stormpiper/stormpiper/spa/build
RUN chmod +x /start-pod.sh /start-reload.sh /start-test-container.sh


FROM python:3.14.11-trixie AS base-builder
RUN apt-get update -y \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean \
    && pip install -U pip wheel setuptools


FROM base-builder AS builder
COPY ./requirements/requirements.txt /requirements.txt
RUN mkdir /core \
    && pip wheel \
    --wheel-dir=/core \
    -r /requirements.txt


FROM python:3.14.11-slim-trixie AS core-env
RUN pip install -U pip wheel setuptools
COPY --from=builder /core /core
COPY ./requirements/requirements.txt /requirements.txt
RUN python -m venv /opt/venv
# Make sure we use the virtualenv:
ENV PATH=/opt/venv/bin:$PATH
RUN pip install \
    --no-index \
    --no-cache-dir \
    --find-links=/core \
    -r /requirements.txt \
    && rm -rf /core/*


FROM base-app AS stormpiper-pod
COPY --from=core-env /opt/venv /opt/venv
EXPOSE 80
CMD /start-pod.sh


FROM stormpiper-pod AS stormpiper-test
COPY ./requirements/requirements_test.txt /requirements_test.txt
COPY ./stormpiper/pytest.ini /stormpiper/pytest.ini
COPY ./stormpiper/prestart-tests.sh /stormpiper/prestart-tests.sh
RUN pip install -r /requirements_test.txt
COPY .coveragerc /stormpiper/.coveragerc
## This will make the container wait, doing nothing, but alive
CMD ["bash", "-c", "while true; do sleep 1; done"]


FROM core-runtime AS bg_worker
# Add a user with an explicit UID/GID and create necessary directories
ENV IMG_USER=bg_worker
RUN addgroup --gid 1000 ${IMG_USER} \
    && adduser --system --disabled-password --uid 1000 --gid 1000 ${IMG_USER} \
    && chown -R ${IMG_USER}:${IMG_USER} /stormpiper
USER ${IMG_USER}
COPY --from=core-env --chown=${IMG_USER} /opt/venv /opt/venv
COPY --chown=${IMG_USER} ./stormpiper/prestart-worker.sh /stormpiper/prestart-worker.sh
COPY --chown=${IMG_USER} ./stormpiper/scripts/run-worker.sh /run-worker.sh
COPY --chown=${IMG_USER} ./stormpiper/scripts/run-beat.sh /run-beat.sh
COPY --chown=${IMG_USER} ./stormpiper/stormpiper /stormpiper/stormpiper
RUN chmod gu+x /run-worker.sh /run-beat.sh /stormpiper/prestart-worker.sh
CMD ["/run-worker.sh"]


# The browser smoke test. The image holds the browsers of one Playwright version:
# keep the tag the same as @playwright/test in the spa's package.json.
FROM mcr.microsoft.com/playwright:v1.66.1-noble AS smoke
WORKDIR /spa
COPY ./stormpiper/stormpiper/spa/package*.json /spa/
RUN npm ci --ignore-scripts
COPY ./stormpiper/stormpiper/spa/playwright.config.js /spa/
COPY ./stormpiper/stormpiper/spa/e2e /spa/e2e
CMD ["npx", "playwright", "test"]


FROM base-builder AS stormpiper-unpinned
COPY ./requirements/requirements_unpinned.txt /requirements_unpinned.txt
RUN pip install -r /requirements_unpinned.txt

# docker stop unpinned
# docker rm unpinned
# docker build . --target stormpiper-unpinned -t unpinned --no-cache
# docker run -it --name unpinned unpinned bash
