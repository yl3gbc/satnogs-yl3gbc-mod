# SatNOGS monitor runtime: DuckDB, Python 3.15, uv, FastAPI, uvicorn, sgp4, db_dev.
# Built once as satnogs-monitor-build:local; the add-ons image copies /opt from it.
# Same sources and refs as the SONIKS monitor; Debian 12 to match the SatNOGS image.
ARG DEBIAN_IMAGE=debian:bookworm-slim

FROM ${DEBIAN_IMAGE} AS duckdb
ARG JOBS=5
ARG DUCKDB_CORE_REF=e08224d653fcade680e471709e9a9035223989df
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential ca-certificates cmake git ninja-build python3 && \
    rm -rf /var/lib/apt/lists/*
RUN git clone --filter=blob:none --no-checkout https://github.com/duckdb/duckdb.git /src/duckdb
WORKDIR /src/duckdb
RUN git checkout "$DUCKDB_CORE_REF" && \
    cmake -G Ninja -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/opt/duckdb \
        -DBUILD_SHELL=OFF -DBUILD_UNITTESTS=OFF && \
    cmake --build build -j ${JOBS} && \
    cmake --install build && \
    git rev-parse HEAD > /opt/duckdb/duckdb-git-hash.txt && \
    test -f /opt/duckdb/lib/libduckdb.so

FROM ${DEBIAN_IMAGE}
ARG JOBS=5
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential ca-certificates curl git pkg-config \
        libbz2-dev libffi-dev liblzma-dev libncurses-dev libreadline-dev \
        libsqlite3-dev libssl-dev uuid-dev zlib1g-dev && \
    rm -rf /var/lib/apt/lists/*
RUN git clone --depth 1 --branch 3.15 https://github.com/python/cpython.git /src/cpython
WORKDIR /src/cpython
RUN ./configure --prefix=/opt/python --with-ensurepip=no && \
    make -j${JOBS} && make install && \
    git rev-parse HEAD > /opt/python/cpython-git-hash.txt
ENV RUSTUP_HOME=/opt/rustup CARGO_HOME=/opt/cargo PATH=/opt/cargo/bin:/opt/python/bin:$PATH
RUN curl -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain stable
RUN cargo install --locked --jobs ${JOBS} --git https://github.com/astral-sh/uv.git --branch main uv
ENV CMAKE_BUILD_PARALLEL_LEVEL=${JOBS} CARGO_BUILD_JOBS=${JOBS} \
    UV_NO_BINARY=1 PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
RUN uv venv --python /opt/python/bin/python3 /opt/monitor && \
    uv pip install --python /opt/monitor/bin/python --no-binary :all: \
        "fastapi @ git+https://github.com/fastapi/fastapi.git@master" \
        "uvicorn @ git+https://github.com/encode/uvicorn.git@main" \
        "sgp4 @ git+https://github.com/brandon-rhodes/python-sgp4.git@master"
COPY --from=db_dev . /src/db_dev
RUN uv pip install --python /opt/monitor/bin/python --no-deps /src/db_dev
COPY --from=duckdb /opt/duckdb /opt/duckdb
ENV DB_DEV_LIBRARY=/opt/duckdb/lib/libduckdb.so
RUN /opt/monitor/bin/python -c "import db_dev; print('libduckdb', db_dev.library_version()); print(db_dev.connect().execute('SELECT 42 AS answer').fetchall())"
