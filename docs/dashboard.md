# Dashboard examples

## Grouped upcoming card

The integration serves the bundled card at
`/floppy/static/floppy-upcoming-card.js`. Add it as a JavaScript Module
resource, then use:

```yaml
type: custom:floppy-upcoming-card
mode: all
layout: grouped
title: Upcoming TV
columns: 3
max_episodes: 24
```

![Grouped upcoming card](images/upcoming-card.png)

*Preview with sample data.*

## Flat list

```yaml
type: custom:floppy-upcoming-card
mode: not_caught_up
layout: list
title: Catch up
```

![Flat upcoming list](images/upcoming-card-list.png)

## Native calendar

```yaml
type: calendar
entities:
  - calendar.floppy_calendar
title: Upcoming TV
```

## Upcoming Media Card

```yaml
type: custom:upcoming-media-card
entity: sensor.floppy_upcoming_episodes
title: Upcoming TV
image_style: poster
title_text: $title
line1_text: $episode
line2_text: $number
line3_text: $day, $date $time
max: 10
```

## Automation example

Notify when a tracked episode is added to the calendar:

```yaml
trigger:
  - platform: calendar
    entity_id: calendar.floppy_calendar
    event: start
action:
  - service: notify.notify
    data:
      title: "Upcoming: {{ trigger.calendar_event.summary }}"
      message: "{{ trigger.calendar_event.description }}"
```


## Separate Floppy test dashboard

`examples/floppy-dashboard.yaml` is a complete dashboard for exercising the
integration without changing an existing dashboard. It has four views:

- **Upcoming** — bundled card plus the native Floppy calendar
- **Movies** — next movie, movie library and tracked movie list
- **Sensors** — every Floppy sensor, history graph and now-playing card
- **History** — the latest 50 plays from Floppy's history feed
- **Card lab** — grouped, flat-list and by-series layouts with different modes
- **Actions** — refresh plus confirmation-gated watch, unwatch, progress and
  scrobble service calls

To install it:

1. Copy `examples/floppy-dashboard.yaml` to the Home Assistant configuration
   folder as `floppy-dashboard.yaml`.
2. Add the bundled card as a **JavaScript Module** under
   **Settings → Dashboards → Resources**:
   `/floppy/static/floppy-upcoming-card.js`
3. Register the dashboard in `configuration.yaml`:

   ```yaml
   lovelace:
     dashboards:
       floppy-test:
         mode: yaml
         title: Floppy
         icon: mdi:movie-open
         show_in_sidebar: true
         filename: floppy-dashboard.yaml
   ```

4. Restart Home Assistant and open `/floppy-test/upcoming`.

The Actions view writes to the live Floppy account. Each write button has a
confirmation dialog, and **Unwatch S43E58** undoes the watch action.

Replace `https://floppy.example.com/calendar` in the example with your own
Floppy URL if you keep the **Open Floppy calendar** action.
