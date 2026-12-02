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
