FROM eclipse-mosquitto:2.0

ARG MOSQ_USER=devuser
ARG MOSQ_PASS=devpass

RUN mosquitto_passwd -b -c /mosquitto/config/pwfile ${MOSQ_USER} ${MOSQ_PASS}

COPY mosquitto.conf /mosquitto/config/mosquitto.conf
