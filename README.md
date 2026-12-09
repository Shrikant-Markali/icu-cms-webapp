# ICU Central Monitoring System (CMS) — Web Application

Web-based migration of the Android ICU Central Monitoring System, enabling real-time multi-bed telemetry monitoring and remote clinical commands over MQTT / AWS IoT Core.

## System Architecture
- **Upstream Telemetry:** ICU Monitors (LAN) → Hospital CMS (Gateway) → AWS IoT Core (MQTT) → Django Backend → Doctor Browser
- **Downstream Commands:** Doctor Browser → Django Backend → AWS IoT Core (MQTT) → Hospital CMS → ICU Monitor