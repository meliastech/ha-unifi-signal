# UniFi Signal

A small Home Assistant integration that reads your UniFi console and adds:

- **A Wi-Fi signal sensor (dBm) for every wireless client**, with the access point, SSID, band, channel,
  experience score and link rates as attributes. Sensors attach to the client's existing device when HA
  already knows it (for example from the built-in UniFi integration).
- **Access point stats**: clients, experience, and per radio (2.4 / 5 / 6 GHz) clients, channel, channel
  utilisation and transmit power.

The built-in UniFi integration tracks presence but doesn't expose signal strength. This fills that gap so
you can graph signal over time and colour devices on a floor plan. It only reads data, never changes your
network.

## Install

1. HACS > Custom repositories > add `https://github.com/meliastech/ha-unifi-signal` as an **Integration**.
2. Install **UniFi Signal** and restart Home Assistant.
3. On the UniFi console create an API key: **Settings > Control Plane > Integrations > Create API Key**.
4. Settings > Devices & services > Add integration > **UniFi Signal**. Enter the console address
   (e.g. `https://192.168.1.1`), the API key and the site (usually `default`). Leave *Verify SSL* off for
   the console's self-signed certificate.

Data refreshes every 60 seconds. A client that disconnects shows as unavailable until it comes back.
New clients get a sensor automatically.

Requires a UniFi OS console (UDM, UDR, UCG, Cloud Key Gen2+) with API-key support (Network 9+).

## Signal guide

| dBm | Quality |
| --- | --- |
| -30 to -60 | Excellent |
| -60 to -67 | Good |
| -67 to -75 | Fair, may struggle with video/calls |
| below -75 | Poor |
