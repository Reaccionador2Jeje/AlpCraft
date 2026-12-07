FROM alpine:3.22
RUN apk add --no-cache openjdk21-jre-headless ca-certificates tini \
    && addgroup -S -g 10001 alpcraft \
    && adduser -S -D -H -u 10001 -G alpcraft alpcraft \
    && mkdir -p /data \
    && chown -R alpcraft:alpcraft /data
COPY entrypoint.sh /usr/local/bin/alpcraft-entrypoint
RUN chmod 0755 /usr/local/bin/alpcraft-entrypoint
USER alpcraft:alpcraft
WORKDIR /data
EXPOSE 25565/tcp
ENTRYPOINT ["/sbin/tini", "--", "/usr/local/bin/alpcraft-entrypoint"]
