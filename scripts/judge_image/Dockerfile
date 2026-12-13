FROM alpine:3.22
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt apk add --no-cache python3 g++ openjdk17-jdk
USER 65534:65534
WORKDIR /tmp
COPY --chmod=0444 runner.py /opt/runner.py
ENTRYPOINT ["python3", "-I", "-B", "/opt/runner.py"]
