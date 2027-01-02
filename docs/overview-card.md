# Cloudless Overview Card

**In one sentence:** the whole system on one screen: the boiler, every room with its sensors and valves, and why each room is heating or not.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/overview-card.png" alt="Overview card as tiles: the boiler on the left, with red supply and blue return pipes to the radiators of every room" width="820"></p>

## When you want it

On a wall tablet or a desktop, to see at a glance what the heating does, or to find out why a room is (not) warm. It shows the state of this moment; for history, schedules and learning, use the [Cloudless Thermostat Card](card.md).

## How to open it

**From the menu:** **Cloudless Thermostat** in Home Assistant's left-hand menu opens it full screen. There is nothing to set up. Reload the browser once after updating. On a phone, the button at the top left opens the menu again.

To hide the item, open **Settings** → **Devices & services** → **Cloudless Multiroom Thermostat** → **Configure** → **System settings**, and switch off **Show Cloudless Thermostat in the menu**. The item disappears right away. With more than one heating system, switch it off for each of them.

**On a dashboard:** it also comes as a card, in the same file as the other card:

1. On your dashboard, open **Edit dashboard** and add a view with the **+** next to the views.
2. Set its **View type** to **Panel (single card)**, so the card fills the screen.
3. Add the **Cloudless Overview Card**.

```yaml
type: custom:cloudless-overview-card
```

It also works in an ordinary view, and on a phone everything stands below each other.

**Two heating systems:** the overview shows one of them, the system you set up first. For the other, add the card to a dashboard and list its rooms under `thermostats`; it then speaks for the system of the first room listed.

## Settings

None are needed: the card finds the rooms and their devices by itself, and takes the boiler entities from the integration's [learning page](learning.md) or the DIYLess telemetry. To point it at other entities, it has the same options as the other card ([Settings](card.md#settings)): `title`, `thermostats`, `boiler`, `hot_water`, `flame`, `modulation`, `ch_enabled`, `fault`, `pressure`, `pressure_min`, `pressure_max`, `water_flow`, `flow_temp`, `return_temp`, `flow_setpoint` and `colors`, plus:

| Option | Default |
|---|---|
| `layout` | `auto`: a house as soon as your rooms have floors in Home Assistant, else tiles. On a phone always tiles. Or always `house` or `tiles` |
| `outdoor` | The outdoor temperature on the learning page. A temperature sensor or a weather entity |
| `flow_limit` | The boiler's maximum flow temperature on the learning page |

Set an entity option to `null` to leave that part out.

## What you see on the card

**House or tiles:** the button at the top right switches between the two layouts below. A phone starts with the tiles, because little is left of the house when the rooms are under each other; turning the phone does not change the layout. Your device remembers what you choose, so a small tablet can show tiles and a big screen the house. A change of the card's `layout` setting counts again after that.

**On top** is the same status line as on the other card, with a few facts next to it: outdoor temperature, water pressure, tap water while it flows, how many rooms ask for heat, and who controls the boiler (**Boiler PID**: the boiler's own thermostat, **Flow PID**: [Flow from the integration](how-it-works.md), **On/off**: a switch).

**Tap Boiler PID** for its settings: Kp, Ki and Kd with what each one does. Administrators can change them there. The card knows these numbers from the [learning page](learning.md); are they not filled in, it opens the page of your boiler thermostat instead. **Flow PID** opens the integration's page, where those gains are set.

**The boiler:** a flame that grows with the modulation and turns amber for hot water, what the boiler does (heating, pumping, hot water, fault), modulation, flow and return temperature with the difference, the flow asked for or the flow limit, and whether it is condensing (return below 55 °C while it burns). When the burner is off, only the outline of the flame is left.

**The pump** next to the flame turns while the boiler pumps water to the rooms, which it also does without the flame. It stands still and grey when it doesn't, and while it heats tap water. It follows your boiler's *central heating active* signal; without that signal there is no pump icon. If your boiler runs its pump on for a while after central heating stops, the card can't see that.

**A tile per room:** temperature and target, its [role](rooms.md#what-you-see-on-the-card), how far it is below target (the bar is full at 2° short), what the schedule does, and the room's devices: temperature sensor (only when it adds something: the line is left out while it shows the same as the big number; the room window always lists it), each radiator valve with how far it is open, windows and the floor pump. A battery at 20 % or lower shows in amber. With Flow from the integration, each room also shows the water temperature it asks for.

The orange border is the room that drives the boiler; a dashed border is a room that heats along.

**The pipes** show where the water goes now, in both layouts:

- **Stripes** run through a pipe where water flows: away from the boiler in the supply, back to it in the return. A room gets water while the boiler pumps to the rooms and one of its valves is open by more than 10 %, or its floor pump runs. A valve that doesn't say how far it is open counts as open.
- **The colour:** the supply is always red and the return always blue. How deep the colour is follows the water temperature at the boiler: the supply goes from pale red at 25 °C to deep red at 45 °C and hotter, the return from pale blue at 40 °C to deep blue at 20 °C and cooler. The degrees are in the boiler block. Without a temperature sensor the colour is in between and never changes.
- **Plain grey** means no flow: that valve is closed, the boiler is off or has a fault, or it is heating tap water.

**The radiators** match the room: one for each of its radiator valves, in the same order as in the list, with flow only while its own valve is open. A room with a floor pump has a loop instead, and a room without valves has one radiator.

The pipes are a drawing: nobody knows where your real pipes run, and the temperature on the way to a room isn't measured.

**Tap a room**, anywhere on its tile, for its window. **Tap its temperature** to change the target and choose how long it lasts, the same as on the other card. A number of the boiler or at the top opens its own entity. The radiator valves have no controls of their own here: the integration sets them, so you change the room instead.

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/overview-card-room.png" alt="Room window of the Living Room: target 20.5°, 1.7° short, asks for heat, water 40° in and 28° out, with the same in words, its devices and its settings" width="620"></p>

It explains the room in four steps (its target and why, what it needs, what it asks for, and the water that flows through it), then the same in plain words. With the learning features on, it also shows the room's heat pump readiness. **Schedule** opens the schedule editor, **History** the history of the room and its devices, and **Edit room** the integration's page with the settings of every room (administrators only).

## The house

<p align="center"><img src="https://raw.githubusercontent.com/BarBaar44/Cloudless-Multiroom-Thermostat/main/docs/images/overview-card-house.png" alt="The overview as a house: the boiler and the Attic under the roof, three rooms on the first floor and the Living Room on the ground floor, with pipes through the floors to the radiators of each room" width="820"></p>

The same boiler and rooms, each on its own floor. A room that gets warm water glows a little. The pipes run through the floors, up to the radiators of every room. The house is taller than the tiles, so a small screen may have to scroll.

You draw nothing: the card reads where your rooms are from Home Assistant. A room's device (or its sensor) is in an **area**, and that area is on a **floor**. If one of those is missing, the card can't tell where the room belongs. The heating works the same either way: this only changes the picture.

### Put your rooms on the right floor

You need an administrator account.

1. **Create your floors.** Go to **Settings > Areas, labels & zones** and choose **Add > Create floor**. Give it a name and a **level**: 0 for the ground floor, 1 for the floor above it, -1 for a basement. The card stacks the floors by level.
2. **Put your areas on them.** On the same page, drag each area onto its floor, or edit the area and choose the floor there. Is there no area for a room yet? Add one with **Add > Create area**.
3. **Put each room in its area.** Go to **Settings > Devices & services > Devices**, search for the room's name and open the device made by Cloudless Multiroom Thermostat. Choose the pencil, pick the **Area** and save. Adding a room from an area does not do this for you.
4. **Put the boiler in its area.** The integration also has a device for the whole heating system, with the name you gave it during setup. Give that one the area where your boiler hangs, for example the attic.

The house changes as soon as you save.

### How the card finds the floor

For a room it looks at these, in this order, and takes the first one that is in an area with a floor: the room's own device, its temperature sensor, its radiator valves, its window sensors. So a room can be in the right place without step 3, when its sensor already has an area.

For the boiler: the device of the heating system, then your boiler's sensors, then the thermostat that runs it.

### What you see when something is missing

| What you see | Why | What to do |
|---|---|---|
| Tiles instead of a house | No room has a floor | Steps 1 to 3. You can also switch to the house with the button at the top right |
| A house with one floor and a note under it | The same, but the house was chosen | Steps 1 to 3 |
| A room in a box under the house, without pipes | That room has no floor, others do | Step 3, and check in step 2 that its area is on a floor |
| A room on the wrong floor | Its device, or the sensor the card used instead, is in another area | Step 3: the room's own device always goes first |
| The boiler on the wrong floor | It follows its sensors or thermostat, or stands on the lowest floor that is not a basement because nothing has an area | Step 4 |
| Floors in the wrong order | A floor has no level, or the wrong one. If any floor has none, the card uses Home Assistant's own order | Step 1: give every floor a level |
| A floor is missing | No room of the integration is on it, and neither is the boiler | Nothing: empty floors are left out |

Under the house is always a link to this page.

## Common questions

**A room blinks, or says No reading.** Its temperature sensor is unavailable, often only for a moment after Home Assistant restarts. For the first 5 minutes the room asks for no heat; after that it blinks and runs on its radiator valve's temperature, or is shut down without any ([what happens](rooms.md#when-the-room-sensor-fails)). A room that is switched off says it too, and the header counts it. If it stays, check the sensor's battery and connection.

**A value is missing.** The card leaves out what it has no entity for. Fill in the boiler entities on the learning page, or in the card's settings.

**The boiler only says On or Off.** There is no flame or central heating sensor, so the card shows the heat source's own state.

**A valve shows no percentage.** Many radiator valves only say whether they are heating: the card then shows *open* or *closed*. A valve that says neither shows only its name.

**Why is every room's water temperature the same?** It is measured at the boiler. The card doesn't guess temperatures it can't measure.

**Is it a floor plan?** No. The house shows which floor a room is on, not which rooms are next to each other: Home Assistant doesn't know that.

**A room is on the wrong floor, or under the house.** See [What you see when something is missing](#what-you-see-when-something-is-missing).

**The flame, the pump and the stripes stand still.** Your device asks for reduced motion, and the card respects that. Stripes still mean that water flows.
