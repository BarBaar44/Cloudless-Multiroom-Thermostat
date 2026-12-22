# Share your learning data

**In one sentence:** when the heating or the learning features don't fit your house, you can send your learning data so they can be improved, and this page shows how, step by step.

> [!IMPORTANT]
> **Your data is anonymized, and you decide if it leaves your house.**
>
> - **Nothing is ever sent automatically.** The export only writes a file on your own Home Assistant. It stays there until you share it yourself.
> - **Rooms get numbers instead of names**: `room_1`, `room_2` and so on.
> - **No names, entity IDs or areas.** Not of your rooms, sensors, TRVs or boiler, and not the name of your heating system.
> - **No dates.** Every time is a day number from the start of the export, with the weekday and the clock time: `d3 Thu 06:30`. Nobody can tell which week it was.
> - **No gas prices or costs, and nothing about who was home.**
> - **The button and the notification send nothing either.** They only write the file and give you links. You open the issue and attach the file yourself.
- **A safety check before writing.** If a room name, the system name or an entity ID would still be in the file, the export stops and writes nothing.
> - **You can read it first.** The file is plain text (JSON). Open it and check it before you share it.

## What is in the file

Only how your house heats: room temperatures and targets, flow and return water temperature, burner and hot water on/off, outdoor temperature, gas use per day, the warm-ups, nights and heating curve the learning features recorded, and the settings that shape them (type of heat source, number of rooms, which rooms drive the heat source, flow limit, PID values). Details are in [Export your learning data](learning.md#export-your-learning-data).

You can add four things about your house: house type, build year, radiators and boiler. They are optional and go into the file exactly as you type them, so don't put your address or your name in them.

## Before you start

The [learning features](learning.md#how-to-turn-it-on) must be on, and have been on for a while: the export holds what they recorded. Two weeks of heating gives a useful picture.

## 1. Run the export

**The quick way:** go to **Settings > Devices & services > Cloudless Multiroom Thermostat**, open your heating system's device and press **Export learning data** (under Diagnostic). It exports the last 14 days. Then go on with step 2.

**With options** (more days, or a few words about your house):

1. In Home Assistant, open **Developer tools > Actions** in the sidebar (older versions: **Services**).
2. Pick **Cloudless Multiroom Thermostat: Export learning data**.
3. Fill in what you like. All fields are optional:
   - **Days**: how many days back (default 14).
   - **House type**, **Build year**, **Radiators**, **Boiler**: a few words help, for example "terraced house", "1985", "panel radiators, underfloor heating downstairs", "Remeha Calenta 25".
   - **Heating system**: only needed if you have more than one.
4. Select **Perform action**.

Or in YAML mode:

```yaml
action: cloudless_multiroom_thermostat.export_learning_data
data:
  days: 14
  house_type: terraced house
  build_year: 1985
  radiators: panel radiators, underfloor heating downstairs
  boiler: Remeha Calenta 25
```

The response shows the file's path and how many warm-ups, nights, gas days and sample sets it holds. The file is in `config/cloudless_multiroom_thermostat/export/` and is called `learning-data-<date>-<time>.json`. A `README.md` next to it says what is in it.

If you get *"the export still holds 1 name(s) or entity ID(s); nothing was written"*, the safety check caught something. Nothing was written. Please mention it in the issue (without a file) so it can be fixed.

## 2. Get the file off Home Assistant

The export shows a notification (the bell in the sidebar) with a **Download the file** link. It works for a day. Click it: it opens in a new tab and the file lands in your downloads. Close the empty tab.

No link, or it expired? Use whichever you already have:

- **File editor** add-on: open the folder icon, go to `cloudless_multiroom_thermostat/export/`, open the menu next to the file and choose **Download**.
- **Studio Code Server** add-on: right-click the file in the explorer and choose **Download**.
- **Samba share** add-on: open `\\homeassistant\config\cloudless_multiroom_thermostat\export\` (Windows) or `smb://homeassistant/config/...` (Mac) and copy the file.
- **SSH / Terminal**: `scp` the file from `/config/cloudless_multiroom_thermostat/export/`.

## 3. Check it

Open the file in any text editor. Search it for your room names, your street, or anything else you would not want to share. You should only find `room_1`, `room_2`, numbers and times like `d3 Thu 06:30`. If you find anything personal, don't share the file and tell us in the issue.

## 4. Send it

Every export gets its own issue. The notification has a link that opens a new **Learning data** issue on GitHub, already filled in for you; drag the file into it. Without the notification: [open a new Learning data issue](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/new?template=learning-data.yml) and drag the file into it. If GitHub refuses the `.json` file, zip it first.

Say what you noticed and when, so it can be found in the data. Rooms are numbered in the order they have in the integration, so write "room_2 is cold at d5 Tue 07:00" rather than naming the room. If the export belongs to an existing issue (for example a room that heats too slowly), mention that issue's number.

You can delete the export folder whenever you like. The learning features don't use it.
