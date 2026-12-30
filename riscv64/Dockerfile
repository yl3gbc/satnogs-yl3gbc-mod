FROM --platform=linux/amd64 librespace/gnuradio:3.10.5.1-satnogs AS ref
USER root
RUN find /etc/apt -name "*.list" -exec sed -n "s/^deb \(.*librespace.*\)/deb-src \1/p" {} + > /tmp/s; mv /tmp/s /etc/apt/sources.list.d/zz-src.list
RUN find /etc/apt -name "*.sources" -exec sed -i "s/^Types: deb$/Types: deb deb-src/" {} +
WORKDIR /src
RUN apt-get update
RUN apt-get source --download-only gr-satnogs=3.1.0.1-1 gr-satellites=5.9.0-1
RUN apt-get download satnogs-flowgraphs=2.7-1
FROM debian:trixie
ENV DEB_BUILD_OPTIONS="nocheck noautodbgsym" DEBIAN_FRONTEND=noninteractive
COPY --from=ref /src /src
WORKDIR /src
RUN apt-get update
RUN apt-get install -y build-essential fakeroot gnuradio gnuradio-dev python3-hamlib python3-soapysdr soapysdr-tools soapysdr0.8-module-all airspy rtl-sdr
RUN dpkg-source -x gr-satnogs_3.1.0.1-1.dsc gr-satnogs
RUN dpkg-source -x gr-satellites_5.9.0-1.dsc gr-satellites
RUN apt-get build-dep -y ./gr-satnogs
RUN apt-get build-dep -y ./gr-satellites
RUN set -e; cd gr-satnogs; dpkg-buildpackage -us -uc -b
RUN set -e; cd gr-satellites; dpkg-buildpackage -us -uc -b
RUN apt-get install -y ./*.deb
