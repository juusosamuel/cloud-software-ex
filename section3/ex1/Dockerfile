FROM alpine:3.22

ENV COUNT=10
ENV NUMBER=8
ENV STRING="Hello Docker!"

COPY . /app
WORKDIR /app
RUN chmod +x /app/*.sh


CMD ["/bin/sh", "-c", "/app/fibonacci.sh $COUNT && /app/reverse_string.sh $STRING && /app/factorial.sh $NUMBER"]