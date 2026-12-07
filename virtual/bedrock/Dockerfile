FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libcurl4 libssl3 libstdc++6 libgcc-s1 tini && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10002 --home-dir /data --shell /usr/sbin/nologin alpcraft \
    && mkdir -p /data /opt/bedrock \
    && chown -R alpcraft:alpcraft /data
COPY runtime/ /opt/bedrock/
COPY entrypoint.sh /usr/local/bin/alpcraft-bedrock-entrypoint
RUN chmod 0755 /usr/local/bin/alpcraft-bedrock-entrypoint /opt/bedrock/bedrock_server
USER alpcraft:alpcraft
WORKDIR /data
EXPOSE 19132/tcp
# NetherNet gameplay uses outbound UDP by default; no fixed UDP port range is published unless the operator configures one.
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/bin/alpcraft-bedrock-entrypoint"]
