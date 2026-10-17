ARG BASE_IMAGE=satnogs-client:local
FROM ${BASE_IMAGE}

ARG ADDONS=""

COPY . /usr/local/src/satnogs-addons/

RUN set -e; \
    for a in ${ADDONS}; do \
        if [ ! -x "/usr/local/src/satnogs-addons/$a/install.sh" ]; then \
            echo "Add-on '$a' not found" >&2; exit 1; \
        fi; \
        echo "Installing add-on: $a"; \
        "/usr/local/src/satnogs-addons/$a/install.sh"; \
    done; \
    echo "${ADDONS}" > /etc/satnogs-addons

ENTRYPOINT ["/usr/local/src/satnogs-addons/entrypoint.sh"]
CMD ["satnogs-client"]
