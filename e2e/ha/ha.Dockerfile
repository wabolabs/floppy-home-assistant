FROM ghcr.io/home-assistant/home-assistant:2026.11.3
COPY e2e/ha/config/ /config/
COPY custom_components/floppy/ /config/custom_components/floppy/
EXPOSE 8123
