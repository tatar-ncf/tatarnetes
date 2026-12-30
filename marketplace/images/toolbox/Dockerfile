# ayda and kubectl for the pod of the chart tatarnetes-toolbox.
# Built from the root of the repository:
#   docker build -f marketplace/images/toolbox/Dockerfile .
FROM registry.k8s.io/kubectl:v1.38.0 AS kubectl

FROM debian:trixie-slim
RUN useradd --uid 1000 --create-home ayda
COPY --from=kubectl /bin/kubectl /usr/local/bin/kubectl
COPY bin /opt/tatarnetes/bin
COPY lib /opt/tatarnetes/lib
COPY data /opt/tatarnetes/data
COPY locale /opt/tatarnetes/locale
COPY kullama /opt/tatarnetes/kullama
RUN ln -s /opt/tatarnetes/bin/ayda /usr/local/bin/ayda
ENV LANG=C.UTF-8 PAGER=cat
WORKDIR /home/ayda
USER 1000:1000
CMD ["sleep", "infinity"]
