<p align="center"><img src="icon.png" alt="Epson Printer Maintenance icon" width="128"></p>

# Epson Printer Maintenance for Home Assistant

Run Epson nozzle checks on a schedule, and trigger nozzle checks or head
cleanings from Home Assistant, without power-cycling the printer and holding
buttons.

Built for an Epson EcoTank ET-1910 used with sublimation ink, where printing a
nozzle check every week keeps the head from drying out. It should work with
other Epson inkjets that accept Epson "Remote Mode" commands over the network.

## How it works

Epson inkjets understand a control language called **Remote Mode**, the same
one Epson's own printer utilities use for maintenance. This integration opens
the printer's raw print port (TCP 9100) on your network and sends:

| Action | Remote Mode command |
|---|---|
| Nozzle check | `NC` |
| Head cleaning | `CH` (all colours) |

Nothing is installed on the printer and no Epson account or cloud service is
involved.

> **Head cleaning uses a noticeable amount of ink.** It is only available as a
> manual button and is never run by the schedule. Print a nozzle check first and
> only clean if the pattern shows gaps.

## Installation

### HACS (recommended)

1. In HACS, open the three-dot menu and choose **Custom repositories**.
2. Add `https://github.com/the-mike-d/epson-maintenance-ha` with type **Integration**.
3. Install **Epson Printer Maintenance** and restart Home Assistant.

### Manual

Copy `custom_components/epson_maintenance` into your `config/custom_components`
folder and restart Home Assistant.

## Setup

**Settings → Devices & services → Add integration → Epson Printer Maintenance**,
then enter the printer's IP address. Give the printer a fixed (reserved) IP
address in your router so it doesn't change. The port is `9100` unless you have
changed it on the printer.

## Entities

| Entity | What it does |
|---|---|
| **Nozzle check** (button) | Prints the nozzle-check pattern now |
| **Head cleaning** (button) | Runs one head cleaning now (manual only) |
| **Nozzle check schedule** (select) | `Off`, `Daily`, or a day of the week. Default `Sunday` |
| **Nozzle check time** (time) | Time of day for the scheduled check. Default `10:00` |
| **Next nozzle check** (sensor) | When the next scheduled check will run |
| **Last nozzle check** / **Last head cleaning** (sensors) | When each was last sent successfully |
| **Online** (binary sensor) | Whether the printer's print port answers (checked every 5 minutes) |

The schedule and the last-run times survive Home Assistant restarts.

## Event for notifications

Every job, scheduled or manual, fires an `epson_maintenance_job` event:

```yaml
event_type: epson_maintenance_job
data:
  printer: Epson ET-1910
  action: nozzle_check        # or head_cleaning
  trigger: schedule           # or manual
  success: true
  error: null                 # error text when success is false
```

Example automation that notifies your phone after a scheduled check:

```yaml
alias: Printer – nozzle check notification
triggers:
  - trigger: event
    event_type: epson_maintenance_job
    event_data:
      action: nozzle_check
      trigger: schedule
actions:
  - action: notify.mobile_app_your_phone
    data:
      title: "🖨️ Nozzle check"
      message: >-
        {{ 'Nozzle check printed. Take a look at the pattern for gaps.'
           if trigger.event.data.success else
           'Scheduled nozzle check could not reach the printer: ' ~ trigger.event.data.error }}
```

## Notes

- A nozzle check prints on whatever paper is loaded.
- The printer has to be powered on and on the network. If it's asleep it usually
  wakes for the job. If it's off, the scheduled run fails and the event says so.
- If the printer accepts the connection but doesn't print, its firmware may
  ignore Remote Mode over the network. Please open an issue with the model
  number.

## Disclaimer

Not affiliated with or endorsed by Epson. Use at your own risk.
