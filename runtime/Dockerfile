ARG BASE_IMAGE
FROM ${BASE_IMAGE}
USER root
COPY DESeq2_1.50.2.tar.gz /tmp/DESeq2_1.50.2.tar.gz
COPY install.R check_runtime.R probe_runtime.py /opt/ai4de/
RUN echo '514f23ae8d274623d80978c30bfa1c6566acd98188bf1aa563970959ea59522f  /tmp/DESeq2_1.50.2.tar.gz' | sha256sum -c - \
    && apt-get update \
    && apt-get install -y --no-install-recommends python3 \
    && Rscript --vanilla /opt/ai4de/install.R \
    && rm -rf /var/lib/apt/lists/* /tmp/DESeq2_1.50.2.tar.gz
ENV OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
USER 1000:1000
WORKDIR /work
ENTRYPOINT []
CMD ["Rscript", "--version"]
