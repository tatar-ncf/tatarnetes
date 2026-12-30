# Headlamp with the plugin of github.com/tatar-ncf/tatarnetes-ui.
FROM --platform=$BUILDPLATFORM alpine:3.23 AS plugin
ARG PLUGIN=https://github.com/tatar-ncf/tatarnetes-ui/releases/download/v7.14.0-tatar.2/tatarnetes-0.2.0.tar.gz
ARG SHA256=1945b3e97c8f739dd1e5ee3986449c9ff804071df070555879b178151ddf6f44
RUN wget -q -O /plugin.tar.gz "$PLUGIN" \
 && echo "$SHA256  /plugin.tar.gz" | sha256sum -c - \
 && mkdir /plugins && tar -xzf /plugin.tar.gz -C /plugins

FROM ghcr.io/headlamp-k8s/headlamp:v0.47.0
COPY --from=plugin /plugins /headlamp/plugins
