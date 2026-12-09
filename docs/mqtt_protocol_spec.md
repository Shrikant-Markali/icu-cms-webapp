
# ICU CMS Web Application — MQTT Protocol & System Specification

## 1. End-to-End Architecture
- **Upstream Telemetry:** ICU Bedside Monitors (LAN) → Local Hospital CMS (Gateway) → AWS IoT Core (MQTT Broker) → Django Backend (MQTT Worker + MySQL) → Doctor Web Browser
- **Downstream Commands:** Doctor Web Browser → Django Backend → AWS IoT Core (MQTT Broker) → Local Hospital CMS → ICU Bedside Monitor

## 2. Authentication & Authorization Model
- **Django ↔ AWS IoT Core:** Mutual TLS (X.509 device certificate + private key) over port `8883`.
- **Doctor Browser ↔ Django:** Django User/Session authentication. Role-based access ensures a logged-in doctor (`<Name>`) can only view and send commands to their assigned `ICU1/Doctor<Name>/Bed<1..16>/...` topics.

## 3. MQTT Topic Hierarchy (Per Doctor & Bed `1..16`)
Base topic prefix: `ICU1/Doctor<Name>/Bed<1..16>`

| Direction | Topic | QoS | Purpose |
| :--- | :--- | :--- | :--- |
| CMS → Web App | `ICU1/Doctor<Name>/Bed<N>/full` | 1 | Complete packet: patient info, vitals, waveforms, alarms, alarmsettings |
| CMS → Web App | `ICU1/Doctor<Name>/Bed<N>/vitals` | 1 | Fast numeric vitals update (`hr`, `spo2`, `resp.rr`, `nibp`) |
| Web App → CMS | `ICU1/Doctor<Name>/Bed<N>/mobileToDesktop` | 1 | Outbound alarm threshold updates |
| CMS → Web App | `ICU1/Doctor<Name>/Bed<N>/desktopToMobile` | 1 | Acknowledgment (`status`, `message`) for threshold updates |
| Web App → CMS | `ICU1/Doctor<Name>/Bed<N>/mobilePrescriptionToDesktop` | 1 | Outbound remote clinical prescription |
| CMS → Web App | `ICU1/Doctor<Name>/Bed<N>/desktopToMobilePrescription` | 1 | Acknowledgment (`status`, `message`) for prescriptions |

## 4. State Merging & Timeout Rules (Parity with `MyBedActivity.kt`)
- **Packet Merging:** `/vitals` packets update numeric readings without overwriting `patient` demographics, `alarms`, or `alarmsettings` received on `/full`.
- **Stale Data Timeout:** If no packet arrives for a bed within **2 seconds**, live vitals are marked stale/offline (`--`).
- **Alarm Severity Codes:** `0` = Normal/Clear, `1` = Low (Cyan), `2` = Medium (Yellow), `3` = High (Red).

## 5. Outbound Command JSON Contracts
- **Alarm Setting Update (`/mobileToDesktop`):**
  `{"type": "alarm_setting", "bed": "1", "doctor": "<emp_id>", "title": "Heart Rate (HR / PR)", "unit": "bpm", "field": "low", "value": 55}`
- **Remote Prescription (`/mobilePrescriptionToDesktop`):**
  `{"type": "prescription", "bed": "1", "doctor": "<emp_id>", "prescription": "<text>"}`

## 6. NIBP Command (`/mobileToDesktop`)
Supports three measurement modes coordinated between the Web App and Desktop Hospital CMS (acknowledged via `/desktopToMobile`):

1. **Manual Mode (Single On-Demand Start / Stop):**
   `{"type": "nibp_command", "bed": "1", "doctor": "<emp_id>", "mode": "manual", "action": "start"}`
   *(Allowed `"action"` values: `"start"`, `"stop"`)*
2. **Auto Mode (Periodic Interval Scheduling):**
   `{"type": "nibp_command", "bed": "1", "doctor": "<emp_id>", "mode": "auto", "action": "start", "interval_minutes": 15}`
3. **Static Mode (Back-to-Back STAT Cycle Burst):**
   `{"type": "nibp_command", "bed": "1", "doctor": "<emp_id>", "mode": "static", "action": "start", "count": 5}`
   *(Executes `count` consecutive cuff inflation/measurement cycles back-to-back and stops automatically after the final reading)*