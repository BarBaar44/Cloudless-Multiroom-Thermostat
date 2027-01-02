/*
 * Cloudless Thermostat Card: https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat (MIT)
 * Built file, do not edit. The sources are in frontend/src/; build with `npm run build` in frontend/.
 */
(() => {
  // translations/nl.json
  var nl_default = {
    "Open the overview": "Open het overzicht",
    "Drives the boiler": "Stuurt de ketel aan",
    "Calls for heat": "Vraagt om warmte",
    "Heats along": "Verwarmt mee",
    "{h} h {m} min": "{h} u {m} min",
    "{m} min": "{m} min",
    Today: "Vandaag",
    "Nothing more changes today.": "Er verandert vandaag niets meer.",
    "{room} waiting": "{room} wacht",
    "{n} rooms waiting": "{n} ruimtes wachten",
    "Hot water": "Warm water",
    "Heating off": "Verwarming uit",
    "Heating off · nobody home": "Verwarming uit · niemand thuis",
    "Heating paused": "Verwarming gepauzeerd",
    "{room} calls for heat": "{room} vraagt warmte",
    "{n} rooms call for heat": "{n} ruimtes vragen warmte",
    "Not heating": "Verwarmt niet",
    "All rooms at target": "Alle ruimtes op doeltemperatuur",
    "{n} days": "{n} dagen",
    "{n} h": "{n} u",
    "Loading…": "Laden…",
    "Couldn't load the boiler history: {error}": "Kon de geschiedenis van de ketel niet laden: {error}",
    now: "nu",
    "Drag across the chart to zoom in, or ctrl + scroll.": "Sleep over de grafiek om in te zoomen, of gebruik ctrl + scrollen.",
    Earlier: "Eerder",
    Later: "Later",
    "Zoom out": "Uitzoomen",
    "Whole period": "Hele periode",
    "No burner history in the recorder.": "Geen brandergeschiedenis in de recorder.",
    "Drove the boiler: {rooms}": "Stuurde de ketel aan: {rooms}",
    "No room drove the boiler": "Geen ruimte stuurde de ketel aan",
    "Heated along: {rooms}": "Verwarmde mee: {rooms}",
    "On average {n} min a burn": "Gemiddeld {n} min per brandperiode",
    "Burner on": "Brander aan",
    "Central heating on": "Centrale verwarming aan",
    "{sub}: short cycling. A lower flow limit can help.": "{sub}: korte stookcycli. Een lagere maximale aanvoertemperatuur kan helpen.",
    "Condensing {share} % of the heating time": "Condenserend gedurende {share} % van de stooktijd",
    "Return below {temp}°: cooler water saves gas": "Retour onder {temp}°: koeler water bespaart gas",
    "Return below {temp}°": "Retour onder {temp}°",
    "Flow {n}° above return while heating": "Aanvoer {n}° boven retour tijdens het stoken",
    "A small spread: the water flows fast or the radiators take little heat": "Klein verschil: het water stroomt snel of de radiatoren nemen weinig warmte op",
    Flow: "Aanvoer",
    Return: "Retour",
    "Flow asked": "Gevraagde aanvoer",
    Flame: "Vlam",
    Demand: "Warmtevraag",
    Modulation: "Modulatie",
    "Condensing below {temp}°": "Condenserend onder {temp}°",
    "{n} start": "{n} start",
    "{n} starts": "{n} starts",
    "Boiler fault": "Storing ketel",
    "The boiler reports a fault. Check its display; heating may not work.": "De ketel meldt een storing. Kijk op het display; de verwarming werkt mogelijk niet.",
    Boiler: "Ketel",
    Schedule: "Schema",
    "Guest mode": "Gastmode",
    "Central heating switch is off": "Schakelaar centrale verwarming staat uit",
    "thermostat offline": "thermostaat offline",
    "boiler heating": "ketel verwarmt",
    "boiler pumping": "ketel pompt",
    "boiler on for hot water": "ketel aan voor warm water",
    "boiler idle": "ketel in rust",
    "Heating for {room} may not work": "Verwarming voor {room} werkt mogelijk niet",
    "Heating may not work": "Verwarming werkt mogelijk niet",
    "Thermostat offline": "Thermostaat offline",
    "{room} calls for heat · boiler status unknown": "{room} vraagt warmte · status ketel onbekend",
    "Boiler status unknown": "Status ketel onbekend",
    "{kind} at {flow} L/min": "{kind}: {flow} L/min",
    Suspended: "Opgeschort",
    "Schedules suspended, tap to resume": "Schema's opgeschort, tik om te hervatten",
    "Schedules on, tap to suspend": "Schema's aan, tik om op te schorten",
    "Guest · until {time}": "Gast · tot {time}",
    "Guest · on": "Gast · aan",
    "Low CH pressure: {p} bar (min {min})": "Lage CV-druk: {p} bar (min. {min})",
    "High CH pressure: {p} bar (max {max})": "Hoge CV-druk: {p} bar (max. {max})",
    "1 room without a schedule · holds {temp}°": "1 ruimte zonder schema · houdt {temp}° aan",
    "{n} rooms without a schedule · holds {temp}°": "{n} ruimtes zonder schema · houden {temp}° aan",
    Close: "Sluiten",
    "past the {time} change": "voorbij de wijziging van {time}",
    "Schedule says {preset} until {time}": "Schema zegt {preset} tot {time}",
    "Follows its schedule": "Volgt het schema",
    "{preset} at {time}": "{preset} om {time}",
    "until {time}": "tot {time}",
    "Keep this until": "Aanhouden tot",
    "Next schedule change": "Volgende schemawijziging",
    "{n} hour": "{n} uur",
    "{n} hours": "{n} uur",
    "Until I change it": "Tot ik het wijzig",
    "schedule off for this room until Back to schedule": "schema uit voor deze ruimte tot Terug naar het schema",
    "Keep when everyone is away": "Behouden als iedereen weg is",
    "Off: this change ends when the house goes away. On: for a visitor Home Assistant doesn't track.": "Uit: deze wijziging eindigt als het huis op afwezig gaat. Aan: voor een bezoeker die Home Assistant niet volgt.",
    "Back to schedule": "Terug naar het schema",
    "Changed by hand until {time}, then {back}": "Met de hand gewijzigd tot {time}, daarna {back}",
    "Scheduling off · you control it": "Schema uit · jij bepaalt",
    "Warms up when another room heats the boiler": "Warmt op als een andere ruimte de ketel laat stoken",
    "the room setting": "de instelling van de ruimte",
    "Keep this for": "Aanhouden voor",
    "no end: the room keeps this": "geen einde: de ruimte houdt dit aan",
    "Then the room goes back to {back}. Above the room temperature turns the room on.": "Daarna gaat de ruimte terug naar {back}. Boven de kamertemperatuur zet de ruimte aan.",
    "Back now": "Nu terug",
    "Heat to {temp}°": "Verwarm naar {temp}°",
    "Set {temp}°": "Stel in op {temp}°",
    "Lower target": "Doeltemperatuur verlagen",
    "Target temperature": "Doeltemperatuur",
    "now {temp}°": "nu {temp}°",
    "Raise target": "Doeltemperatuur verhogen",
    "Rooms without a schedule": "Ruimtes zonder schema",
    "Each holds the Temperature without schedule until you choose": "Elke ruimte houdt de Temperatuur zonder schema aan tot je kiest",
    "Make schedule": "Schema maken",
    "Scheduling off": "Schema uit",
    "Make schedule starts with Eco, Warm 07:00 to 22:00, Eco, every day. Scheduling off: the room is yours, with presets and targets set by hand.": "Schema maken begint met Eco, Warm van 07:00 tot 22:00, Eco, elke dag. Schema uit: de ruimte is van jou, met voorinstellingen en doeltemperaturen die je zelf instelt.",
    "Start with this day, every day; change it in the Week view later.": "Begin met deze dag, elke dag; wijzig dit later in de weekweergave.",
    "{eco} until 07:00, {warm} until 22:00, then {eco2} again.": "{eco} tot 07:00, {warm} tot 22:00, daarna weer {eco2}.",
    Cancel: "Annuleren",
    "Save schedule": "Schema opslaan",
    "Someone is home": "Er is iemand thuis",
    "For visitors Home Assistant doesn't track. Presence is ignored and every room follows its schedule, as if you were home.": "Voor bezoekers die Home Assistant niet volgt. Aanwezigheid wordt genegeerd en elke ruimte volgt haar schema, alsof je thuis bent.",
    Ends: "Eindigt",
    "Until I turn it off": "Tot ik het uitzet",
    "stays on when you come home and leave again": "blijft aan als je thuiskomt en weer weggaat",
    "At a set time": "Op een vast tijdstip",
    "Turn off": "Uitzetten",
    Save: "Opslaan",
    "Start guest mode": "Gastmode starten",
    Colors: "Kleuren",
    Title: "Titel",
    "Rooms (empty: all rooms of Cloudless Multiroom Thermostat)": "Ruimtes (leeg: alle ruimtes van Cloudless Multiroom Thermostat)",
    "Show rooms that are off": "Toon ruimtes die uit staan",
    "Central heating active": "Centrale verwarming aan",
    "Hot water active": "Warm water aan",
    "Flame on": "Vlam aan",
    "Relative modulation level": "Relatief modulatieniveau",
    "Central heating enabled": "Centrale verwarming ingeschakeld",
    "CH water pressure": "Waterdruk CV",
    "Boiler fault indication": "Storingsmelding ketel",
    "Water flow (L/min, optional)": "Waterdebiet (L/min, optioneel)",
    "Flow water temperature (Boiler view)": "Aanvoertemperatuur (ketelweergave)",
    "Return water temperature (Boiler view)": "Retourtemperatuur (ketelweergave)",
    "Flow setpoint (Boiler view, optional)": "Gewenste aanvoertemperatuur (ketelweergave, optioneel)",
    "Boiler view: hours of history (0: no Boiler view)": "Ketelweergave: uren geschiedenis (0: geen ketelweergave)",
    "Low pressure threshold": "Drempel lage druk",
    "High pressure threshold": "Drempel hoge druk",
    "Setpoint step": "Stapgrootte doeltemperatuur",
    Now: "Nu",
    "No warm-up right now": "Op dit moment geen opwarming",
    "{room} warming up from {from}° to {to}° since {time}": "{room} warmt op van {from}° naar {to}° sinds {time}",
    "{room} on target, watching the overshoot": "{room} op doeltemperatuur, bewaakt het doorschieten",
    "PID advice: {advice}": "PID-advies: {advice}",
    "Last night ended {n}° above the prediction": "De afgelopen nacht eindigde {n}° boven de voorspelling",
    "Last night ended {n}° below the prediction": "De afgelopen nacht eindigde {n}° onder de voorspelling",
    "Night model: start the morning warm-up at {time}": "Nachtmodel: start de ochtendopwarming om {time}",
    "Night model: {state}": "Nachtmodel: {state}",
    proven: "bewezen",
    learning: "leert",
    "Couldn't load the warm-ups: {error}": "Kon de opwarmingen niet laden: {error}",
    "No warm-ups recorded yet.": "Nog geen opwarmingen vastgelegd.",
    "{from}° to {to}° in {min} min": "{from}° naar {to}° in {min} min",
    overshoot: "doorschieten",
    "What it learned": "Wat het geleerd heeft",
    Presets: "Voorinstellingen",
    "Heating system": "Verwarmingssysteem",
    "Tap a temperature to change it, or a preset to rename it, pick its colour or remove it. Not used means Off in that room.": "Tik op een temperatuur om die te wijzigen, of op een voorinstelling om die te hernoemen, een kleur te kiezen of te verwijderen. Niet gebruikt betekent Uit in die ruimte.",
    Off: "Uit",
    "uses the system off temperature for every room": "gebruikt de uit-temperatuur van het systeem voor elke ruimte",
    "+ Add preset": "+ Voorinstelling toevoegen",
    "Preset {n}": "Voorinstelling {n}",
    Unavailable: "Niet beschikbaar",
    "Paused · window open": "Gepauzeerd · raam open",
    Away: "Afwezig",
    Paused: "Gepauzeerd",
    Heating: "Verwarming",
    Pumping: "Pompt",
    "Waits to heat along": "Wacht om mee te verwarmen",
    Reached: "Bereikt",
    "Pumping along": "Pompt mee",
    "Heating along": "Verwarmt mee",
    "Weekly run · valves and floor heating": "Wekelijkse ronde · kranen en vloerverwarming",
    "Valve exercise · open a few minutes": "Kranen oefenen · een paar minuten open",
    "Floor heating weekly run · a few minutes": "Vloerverwarming wekelijkse ronde · een paar minuten",
    "Bypass · always open": "Bypass · altijd open",
    "Away · lowered to {temp}": "Afwezig · verlaagd naar {temp}",
    "Frost guard · heats to {temp}": "Vorstbeveiliging · verwarmt naar {temp}",
    "Sun assist · {preset} waits, checks {time}": "Zonhulp · {preset} wacht, controleert om {time}",
    "Sun assist · {preset} waits": "Zonhulp · {preset} wacht",
    "Sun assist · reading the forecast": "Zonhulp · leest de voorspelling",
    "{preset} → Off (not used here)": "{preset} → Uit (niet gebruikt hier)",
    "{preset} by {time} · warming up since {since}": "{preset} om {time} · warmt op sinds {since}",
    "{preset} by {time}": "{preset} om {time}",
    "starts {time}": "start om {time}",
    "not learned yet": "nog niet geleerd",
    Water: "Water",
    "Cold water": "Koud water",
    "not used": "niet gebruikt",
    Temperature: "Temperatuur",
    "Use here": "Hier gebruiken",
    "Not used": "Niet gebruikt",
    Lower: "Lager",
    Raise: "Hoger",
    "Preset name": "Naam voorinstelling",
    "Preset colour": "Kleur voorinstelling",
    Remove: "Verwijderen",
    "Eco and Warm are built in: rename or recolour them, they can't be removed.": "Eco en Warm zijn vast: je kunt ze hernoemen of een andere kleur geven, maar niet verwijderen.",
    "A preset still used in a schedule can't be removed.": "Een voorinstelling die nog in een schema staat, kan niet worden verwijderd.",
    "One block for the whole day: split it to get a switch point you can move.": "Eén blok voor de hele dag: splits het om een schakelmoment te krijgen dat je kunt verplaatsen.",
    From: "Van",
    "Start 15 minutes earlier": "Start 15 minuten eerder",
    "Start 15 minutes later": "Start 15 minuten later",
    To: "Tot",
    "End 15 minutes earlier": "Einde 15 minuten eerder",
    "End 15 minutes later": "Einde 15 minuten later",
    "Warm by {time}": "Warm om {time}",
    "Starts early, as late as the room's learned warm-up allows": "Begint eerder, zo laat als de geleerde opwarming van de ruimte toelaat",
    off: "uit",
    Time: "Tijd",
    Preset: "Voorinstelling",
    "not used: Off": "niet gebruikt: Uit",
    "Warm by this time: the room starts early": "Warm op dit tijdstip: de ruimte begint eerder",
    by: "om",
    "Remove switch point": "Schakelmoment verwijderen",
    "No rooms found": "Geen ruimtes gevonden",
    "Room temperature": "Kamertemperatuur",
    "Targets can't be changed until this room has a schedule, or you take it over yourself.": "Doeltemperaturen zijn pas te wijzigen als deze ruimte een schema heeft, of als je het zelf overneemt.",
    "Turn heating on": "Verwarming aanzetten",
    "Heats along only: never starts the boiler. Tap to turn heating off": "Verwarmt alleen mee: start de ketel nooit. Tik om de verwarming uit te zetten",
    "Turn heating off": "Verwarming uitzetten",
    "Keep this until…": "Aanhouden tot…",
    "Set the temperature and for how long": "Stel de temperatuur in en hoe lang",
    "No schedule · holds {temp}": "Geen schema · houdt {temp} aan",
    "Schedules can't be read · holds {temp}": "Schema's kunnen niet worden gelezen · houdt {temp} aan",
    "Suspended · holds {temp}": "Opgeschort · houdt {temp} aan",
    "Until {time}, then {back}": "Tot {time}, daarna {back}",
    "Off until {time}, then {back}": "Uit tot {time}, daarna {back}",
    "By hand until you change it": "Met de hand tot je het wijzigt",
    "Off until you change it": "Uit tot je het wijzigt",
    "Manual {temp}": "Handmatig {temp}",
    "until you change it": "tot je het wijzigt",
    "stays when away": "blijft bij afwezigheid",
    "{from} to {to}": "{from} tot {to}",
    "Undo (Ctrl+Z)": "Ongedaan maken (Ctrl+Z)",
    Undo: "Ongedaan maken",
    "Redo (Ctrl+Y)": "Opnieuw (Ctrl+Y)",
    Redo: "Opnieuw",
    "Edit schedule": "Schema bewerken",
    "{room} has no schedule": "{room} heeft geen schema",
    "Scheduling is off: the room keeps the temperature you set. Its last week is kept; turn scheduling on with it, or start over from the default week.": "Schema is uit: de ruimte houdt de temperatuur aan die je instelde. Het laatste schema is bewaard; zet het schema ermee weer aan, of begin opnieuw met de standaardweek.",
    "The room keeps the temperature you set. Make a schedule to start from the default week (Warm 07:00 to 22:00, Eco the rest of the day).": "De ruimte houdt de temperatuur aan die je instelde. Maak een schema om te beginnen met de standaardweek (Warm van 07:00 tot 22:00, Eco de rest van de dag).",
    "Nothing changes until you save.": "Er verandert niets tot je opslaat.",
    "Use its last week": "Laatste schema gebruiken",
    "Start from the default week": "Beginnen met de standaardweek",
    "heats along only": "verwarmt alleen mee",
    "scheduling off": "schema uit",
    "no schedule": "geen schema",
    "{room} has no schedule yet: this is the default week. Save starts it.": "{room} heeft nog geen schema: dit is de standaardweek. Opslaan start het schema.",
    "Scheduling is off for {room}: Save turns it on with this week.": "Schema is uit voor {room}: Opslaan zet het aan met deze week.",
    "Unsaved changes in {room}.": "Niet-opgeslagen wijzigingen in {room}.",
    "Save and switch": "Opslaan en wisselen",
    "Save and close": "Opslaan en sluiten",
    Discard: "Verwerpen",
    Stay: "Blijven",
    Room: "Ruimte",
    "not used · Off": "niet gebruikt · Uit",
    "At most {max} switch points per day: {days}": "Maximaal {max} schakelmomenten per dag: {days}",
    "Painting {preset}: drag over a day, or down over more days": "{preset} schilderen: sleep over een dag, of omlaag over meer dagen",
    "Drag a preset onto a day, or tap it and drag over the days": "Sleep een voorinstelling op een dag, of tik erop en sleep over de dagen",
    "Drag onto other days to copy": "Sleep naar andere dagen om te kopiëren",
    "Drag a white switch point to change its time, or drag a block to move it. Tap a block to select it; tap it again to split it there. Drag a day's name onto other days to copy it. Everything snaps to 15 minutes.": "Sleep een wit schakelmoment om de tijd te wijzigen, of sleep een blok om het te verplaatsen. Tik op een blok om het te selecteren; tik nogmaals om het daar te splitsen. Sleep de naam van een dag naar andere dagen om die te kopiëren. Alles springt naar stappen van 15 minuten.",
    "Selected block": "Geselecteerd blok",
    "Split block": "Blok splitsen",
    "Remove block": "Blok verwijderen",
    "Copy day to…": "Dag kopiëren naar…",
    "Switch points": "Schakelmomenten",
    "+ Add switch point": "+ Schakelmoment toevoegen",
    "Also use for": "Ook gebruiken voor",
    "{room} doesn't use {presets}: that becomes Off there.": "{room} gebruikt {presets} niet: dat wordt daar Uit.",
    "Copy schedule": "Schema kopiëren",
    "From {room} to": "Van {room} naar",
    "The rooms you pick get this week; their changes by hand end.": "De ruimtes die je kiest krijgen deze week; hun wijzigingen met de hand eindigen.",
    "Copy anyway": "Toch kopiëren",
    Copy: "Kopiëren",
    "Heats along only: never starts the boiler. The schedule sets what it heats to while another room heats.": "Verwarmt alleen mee: start de ketel nooit. Het schema bepaalt waarop de ruimte verwarmt terwijl een andere ruimte verwarmt.",
    Mon: "ma",
    Tue: "di",
    Wed: "wo",
    Thu: "do",
    Fri: "vr",
    Sat: "za",
    Sun: "zo",
    Monday: "Maandag",
    Tuesday: "Dinsdag",
    Wednesday: "Woensdag",
    Thursday: "Donderdag",
    Friday: "Vrijdag",
    Saturday: "Zaterdag",
    Sunday: "Zondag",
    "Shadow mode, day {day} of your trial: nothing is controlled. Tap for the report.": "Schaduwmode, dag {day} van je proef: er wordt niets geregeld. Tik voor het rapport.",
    "would start at the same time": "zou op hetzelfde moment starten",
    "would stop at the same time": "zou op hetzelfde moment stoppen",
    "would start {t} earlier": "zou {t} eerder starten",
    "would start {t} later": "zou {t} later starten",
    "would stop {t} earlier": "zou {t} eerder stoppen",
    "would stop {t} later": "zou {t} later stoppen",
    "{t} below target": "{t} onder de doeltemperatuur",
    "{t} over target, up to {max}°": "{t} boven de doeltemperatuur, tot {max}°",
    "{t} heated while off": "{t} verwarmd terwijl uit",
    "TRV target different for {t}": "Doeltemperatuur radiatorkraan {t} anders",
    "TRV targets as it would set them": "Doeltemperaturen radiatorkranen zoals het ze zou instellen",
    "No comfort misses or overshoot": "Geen gemiste comfort of doorschieten",
    House: "Huis",
    "No sensor says when your heating is on, so only room temperatures are compared.": "Geen sensor meldt wanneer je verwarming aan is, dus alleen de kamertemperaturen worden vergeleken.",
    "Add a flame or CH active sensor on the learning page, or use a thermostat that reports when it heats.": "Voeg op de leerpagina een vlam- of CV-aan-sensor toe, of gebruik een thermostaat die meldt wanneer hij verwarmt.",
    "Heating on {actual}, it would have asked for {shadow}": "Verwarming aan {actual}, het zou {shadow} gevraagd hebben",
    "{n} burner starts, {rate} an hour": "{n} branderstarts, {rate} per uur",
    "{t} into closed valves": "{t} tegen dichte kranen in",
    "{t} with nobody home": "{t} terwijl niemand thuis was",
    "On average it {timing}": "Gemiddeld {timing}",
    " and ": " en ",
    "Gas estimate once gas per degree-day is proven": "Gasschatting zodra gas per graaddag bewezen is",
    "Gas estimate after an hour of heating with a gas meter": "Gasschatting na een uur verwarmen met een gasmeter",
    "the same gas": "evenveel gas",
    "{n} m³ less gas": "{n} m³ minder gas",
    "{n} m³ more gas": "{n} m³ meer gas",
    "Estimate: about {what}, from your {rate} m³ per hour of heating": "Schatting: ongeveer {what}, uitgaand van je {rate} m³ per uur verwarmen",
    "would heat": "zou verwarmen",
    "your heating heated": "je verwarming verwarmde",
    "Nothing yet": "Nog niets",
    "Nothing says when your heating is on: add a CH active or burner flame sensor on the learning page": "Niets meldt wanneer je verwarming aan is: voeg op de leerpagina een CV-aan- of brandervlam-sensor toe",
    "The learning features are off: switch them on, so warm-ups are learned": "De leerfuncties staan uit: zet ze aan, zodat opwarmingen worden geleerd",
    "Ready for Control": "Klaar voor Regelen",
    "Every room has learned its warm-up. Switch to Control in the Repairs of Home Assistant, or in the system's options.": "Elke ruimte heeft haar opwarming geleerd. Schakel over naar Regelen in de Reparaties van Home Assistant, of in de opties van het systeem.",
    "{n} of {needed} warm-ups learned": "{n} van {needed} opwarmingen geleerd",
    "Before Control": "Voor Regelen",
    Flags: "Meldingen",
    "What it would have sent": "Wat het zou hebben gestuurd",
    "Measured: what your current heating did. Nothing is sent while in shadow mode; switch to Control in the system's options.": "Gemeten: wat je huidige verwarming deed. In schaduwmode wordt niets verstuurd; schakel over naar Regelen in de opties van het systeem.",
    "Last {n} day, measured": "Laatste {n} dag, gemeten",
    "Last {n} days, measured": "Laatste {n} dagen, gemeten",
    "No room has a schedule yet: Make schedule on a room first.": "Nog geen ruimte heeft een schema: maak eerst een schema voor een ruimte.",
    "Edit {name}": "{name} bewerken",
    "Tap a day to edit it. Away and open windows still win over the schedule.": "Tik op een dag om die te bewerken. Afwezig en open ramen gaan nog steeds voor het schema.",
    "Copy to room…": "Kopiëren naar ruimte…",
    "Turn schedule on": "Schema aanzetten",
    "Turn off schedule": "Schema uitzetten",
    "Today · {day}": "Vandaag · {day}",
    "Coming up": "Straks",
    "No schedule · holds {temp}°": "Geen schema · houdt {temp}° aan",
    "Change by hand ends": "Wijziging met de hand eindigt",
    "Gas per degree-day": "Gas per graaddag",
    "Night cooldown model": "Nachtkoelingsmodel",
    "PID advice": "PID-advies",
    "too short": "te kort",
    "not the room to follow": "niet de ruimte om te volgen",
    "another room took over": "een andere ruimte nam het over",
    "target changed by hand": "doeltemperatuur met de hand gewijzigd",
    "schedule changed": "schema gewijzigd",
    "window open": "raam open",
    "long hot water run": "lange warmwaterronde",
    "target not reached": "doeltemperatuur niet bereikt",
    "flow limit changed": "maximale aanvoertemperatuur gewijzigd",
    "heating stopped": "verwarming gestopt",
    "Not used: {reason}": "Niet gebruikt: {reason}",
    unknown: "onbekend",
    "Not used: {reason} and {n} more": "Niet gebruikt: {reason} en {n} meer",
    Rooms: "Ruimtes",
    Shadow: "Schaduw",
    Week: "Week",
    Learning: "Leren",
    "heating on while every valve was closed": "verwarming aan terwijl alle kranen dicht waren",
    "heating on with nobody home": "verwarming aan terwijl niemand thuis was",
    Idle: "Rust",
    Offline: "Offline",
    Fault: "Storing",
    "Pressure warning": "Drukwaarschuwing",
    "Rooms in heat": "Ruimtes die verwarmen",
    "Water flow": "Waterstroom",
    "Accent (buttons, selection)": "Accent (knoppen, selectie)",
    "Change by hand": "Wijziging met de hand",
    "below 0°": "onder 0°",
    "0–8°": "0–8°",
    "8–15°": "8–15°",
    "above 15°": "boven 15°",
    "Progress to proven": "Voortgang naar bewezen",
    "Minutes to target vs outdoor °C": "Minuten tot doel tegen buiten °C",
    "No warm-ups with an outdoor temperature yet.": "Nog geen opwarmingen met een buitentemperatuur.",
    "{n}° outside": "{n}° buiten",
    Model: "Model",
    "Overshoot per warm-up": "Doorschieten per opwarming",
    "No warm-ups with an overshoot yet.": "Nog geen opwarmingen met doorschieten.",
    "steady ±{n}°": "stabiel ±{n}°",
    "PID check": "PID-controle",
    "Night model: forecast vs morning": "Nachtmodel: voorspelling tegen ochtend",
    "No predicted nights yet.": "Nog geen voorspelde nachten.",
    "ended {n}° above the prediction": "eindigde {n}° boven de voorspelling",
    "ended {n}° below the prediction": "eindigde {n}° onder de voorspelling",
    "to come": "nog te komen",
    "Average error {avg}°, {where} the {target}° target. Worst night {worst}°.": "Gemiddelde afwijking {avg}°, {where} het doel van {target}°. Slechtste nacht {worst}°.",
    inside: "binnen",
    outside: "buiten",
    "{n} of {total} nights": "{n} van {total} nachten",
    "Not enough measurements of the flow yet.": "Nog te weinig metingen van de aanvoer.",
    "flow {n}° at {out}° outside": "aanvoer {n}° bij {out}° buiten",
    "Not enough measurements for a line yet.": "Nog te weinig metingen voor een lijn.",
    "Estimated flow temperature the room holds at {out}° outside: about {n}°.": "Geschatte aanvoertemperatuur die de ruimte op temperatuur houdt bij {out}° buiten: ongeveer {n}°.",
    "{n} measurements": "{n} metingen",
    "Since {name} {from} → {to}: {count}, average overshoot {avg}° (before: {before}°).": "Sinds {name} {from} → {to}: {count}, gemiddeld doorschieten {avg}° (daarvoor: {before}°).",
    "Average overshoot {avg}° over {count}; steady is within ±{band}°.": "Gemiddeld doorschieten {avg}° over {count}; stabiel is binnen ±{band}°.",
    "{n} warm-up": "{n} opwarming",
    "{n} warm-ups": "{n} opwarmingen",
    "Enough nights, not accurate enough yet": "Genoeg nachten, nog niet nauwkeurig genoeg",
    "Enough data, not proven yet": "Genoeg gegevens, nog niet bewezen",
    "Dashed line: what the model expects per outdoor band. Tap a dot for that warm-up.": "Streeplijn: wat het model verwacht per buitentemperatuurband. Tik op een stip voor die opwarming.",
    "{n} not used, mostly: {reason}.": "{n} niet gebruikt, meestal: {reason}.",
    "Overshoot per warm-up: {room}": "Doorschieten per opwarming: {room}",
    "Above 0: ended warmer than predicted; below 0: colder.": "Boven 0: eindigde warmer dan voorspeld; onder 0: kouder.",
    "Heating curve: flow °C": "Stooklijn: aanvoer °C",
    Coast: "Nawarmte",
    "Top-ups": "Bijverwarmingen",
    "Predicted within": "Voorspeld binnen",
    "{n} top-up": "{n} bijverwarming",
    "{n} top-ups": "{n} bijverwarmingen",
    "before 10:00": "voor 10:00",
    "10:00 to 13:00": "10:00 tot 13:00",
    "13:00 to 15:00": "13:00 tot 15:00",
    "after 15:00": "na 15:00",
    Colder: "Kouder",
    Warmer: "Warmer",
    Older: "Ouder",
    Newer: "Nieuwer",
    "Whole range": "Hele bereik",
    "Floor pump": "Vloerpomp",
    "Changed by hand, until {time}.": "Met de hand gewijzigd, tot {time}.",
    "Changed by hand, until you change it.": "Met de hand gewijzigd, tot je het wijzigt.",
    "Bypass: this room is always open.": "Bypass: deze ruimte staat altijd open.",
    "The room is switched off.": "De ruimte staat uit.",
    "A window or door is open, so this room pauses.": "Er staat een raam of deur open, dus deze ruimte pauzeert.",
    "Paused by hand.": "Met de hand gepauzeerd.",
    "Everyone is away, so this room pauses.": "Iedereen is weg, dus deze ruimte pauzeert.",
    "Its preset means off in this room.": "De voorinstelling betekent uit in deze ruimte.",
    "Off, but it heats to {temp} against frost.": "Uit, maar verwarmt naar {temp} tegen vorst.",
    "Everyone is away: lowered to {temp}.": "Iedereen is weg: verlaagd naar {temp}.",
    "Waits for the sun before it warms up.": "Wacht op de zon voor het opwarmen.",
    "Started early, to be warm at {time}.": "Eerder gestart, om warm te zijn om {time}.",
    "{preset} from the schedule, until {time}.": "{preset} uit het schema, tot {time}.",
    "{preset} from the schedule.": "{preset} uit het schema.",
    "Scheduling is off: the temperature you set.": "Schema is uit: de temperatuur die je instelde.",
    "No schedule yet: the temperature without a schedule.": "Nog geen schema: de temperatuur zonder schema.",
    "Schedules are suspended: the temperature without a schedule.": "Schema's zijn opgeschort: de temperatuur zonder schema.",
    "The schedules can't be read: the temperature without a schedule.": "De schema's kunnen niet worden gelezen: de temperatuur zonder schema.",
    Target: "Doeltemperatuur",
    "It needs the most heat, so it drives the boiler.": "Heeft de meeste warmte nodig en stuurt dus de ketel aan.",
    "Below target, so it asks for heat.": "Onder de doeltemperatuur, dus vraagt warmte.",
    "It warms along while another room drives the boiler.": "Verwarmt mee terwijl een andere ruimte de ketel aanstuurt.",
    "Below target, but it never starts the boiler: it waits until another room heats.": "Onder de doeltemperatuur, maar start de ketel nooit: wacht tot een andere ruimte verwarmt.",
    "Warm enough: it asks for nothing.": "Warm genoeg: vraagt niets.",
    "While paused it asks for nothing.": "Vraagt niets zolang de ruimte gepauzeerd is.",
    "While off it asks for nothing.": "Vraagt niets zolang de ruimte uit staat.",
    "{n}° short": "{n}° tekort",
    "{n}° above": "{n}° erboven",
    "At target": "Op temperatuur",
    "The highest request, so it sets the water temperature.": "De hoogste vraag, dus deze ruimte bepaalt de watertemperatuur.",
    "Another room asks for warmer water.": "Een andere ruimte vraagt warmer water.",
    "{p}° for the gap now, {i}° built up while short.": "{p}° voor het verschil nu, {i}° opgebouwd tijdens het tekort.",
    "Asks for no water now.": "Vraagt nu geen water.",
    Heat: "Warmte",
    "The heat source only knows on and off.": "De CV kent alleen aan en uit.",
    "The boiler's thermostat works out how warm the water must be.": "De thermostaat van de ketel bepaalt hoe warm het water moet zijn.",
    "The boiler's status is unknown.": "De status van de ketel is onbekend.",
    "The boiler makes hot water first.": "De ketel maakt eerst warm water.",
    "The boiler isn't running for the rooms.": "De ketel draait nu niet voor de ruimtes.",
    "The floor pump is off.": "De vloerpomp staat uit.",
    "Every valve in this room is closed.": "Alle kranen in deze ruimte zijn dicht.",
    None: "Geen",
    Flows: "Stroomt",
    "No sensor for the water temperature.": "Geen sensor voor de watertemperatuur.",
    "Measured at the boiler: every room gets the same water.": "Gemeten bij de ketel: elke ruimte krijgt hetzelfde water.",
    Need: "Behoefte",
    "Asks for water": "Vraagt water",
    "Water in → out": "Water in → uit",
    "{room} is {now} and off.": "{room} is {now} en staat uit.",
    "{room} is {now} and its target is {target}.": "{room} is {now} en de doeltemperatuur is {target}.",
    "It asks for water of {n}°.": "De ruimte vraagt water van {n}°.",
    "The boiler sends water of {n}° through its heaters.": "De ketel stuurt water van {n}° door de radiatoren of de vloer.",
    "Warm water flows through its heaters.": "Er stroomt warm water door de radiatoren of de vloer.",
    "Ready: stays warm with water of {flow}°.": "Gereed: blijft warm met water van {flow}°.",
    "Needs water of {ready}°. A heat pump works best at 45° or lower.": "Heeft water van {ready}° nodig. Een warmtepomp werkt het best op 45° of lager.",
    "Radiator too small for water of 45°: it would need {factor} times the output.": "Radiator te klein voor water van 45°: er is {factor} keer het vermogen nodig.",
    "Needs water of more than 70°. A heat pump works best at 45° or lower.": "Heeft water van meer dan 70° nodig. Een warmtepomp werkt het best op 45° of lager.",
    "Not enough measurements yet.": "Nog te weinig metingen.",
    "A bigger radiator, a fan on the radiator or better insulation helps.": "Een grotere radiator, een ventilator op de radiator of betere isolatie helpt.",
    "An estimate: not tested below 0° outside yet.": "Een schatting: nog niet getest onder 0° buiten.",
    "On/off": "Aan/uit",
    "OpenTherm Gateway": "OpenTherm Gateway",
    Menu: "Menu",
    "Shadow mode: this shows what it would do, nothing is controlled.": "Schaduwmode: dit toont wat het zou doen, er wordt niets geregeld.",
    Outdoor: "Buiten",
    Pressure: "Waterdruk",
    "Tap water": "Tapwater",
    "Rooms asking": "Ruimtes die vragen",
    "{n} of {total}": "{n} van {total}",
    Control: "Regeling",
    "Flow PID": "Aanvoer-PID",
    "Boiler PID": "Ketel-PID",
    On: "Aan",
    "Burner off": "Brander uit",
    "Flow − return": "Aanvoer − retour",
    "No flame or temperature sensors": "Geen vlam- of temperatuursensoren",
    Condensing: "Condenseert",
    yes: "ja",
    no: "nee",
    "Hot water running": "Warm water loopt",
    "Hot water off": "Warm water uit",
    "Flow limit": "Maximale aanvoer",
    "{n} · sets the flow": "{n} · bepaalt de aanvoer",
    "Flow request": "Gevraagde aanvoer",
    unavailable: "niet beschikbaar",
    "No room sensor: uses the TRV reading": "Geen temperatuursensor: gebruikt de radiatorkraan",
    "No room sensor": "Geen temperatuursensor",
    open: "open",
    closed: "dicht",
    running: "draait",
    "battery {n}%": "batterij {n}%",
    "battery low": "batterij laag",
    History: "Geschiedenis",
    "Edit room": "Ruimte bewerken",
    "What happens": "Wat er gebeurt",
    Devices: "Apparaten",
    Settings: "Instellingen",
    on: "aan",
    suspended: "opgeschort",
    "can't be read": "niet leesbaar",
    "Drives the heat source": "Stuurt de CV aan",
    "Heat pump readiness": "Warmtepompgereedheid",
    "Flow water temperature": "Aanvoertemperatuur",
    "Return water temperature": "Retourtemperatuur",
    "Outdoor temperature": "Buitentemperatuur",
    "Pumping to the rooms": "Pompt naar de ruimtes",
    "Not pumping to the rooms": "Pompt niet naar de ruimtes",
    "PID settings": "PID-instellingen",
    "{min} to {max}": "{min} tot {max}",
    "How hard it heats for each degree a room is short": "Hoe hard hij stookt per graad die een ruimte tekortkomt",
    "How fast it adds heat while a room stays short": "Hoe snel er warmte bij komt zolang een ruimte tekortkomt",
    "How much it holds back while a room warms up fast": "Hoeveel hij inhoudt als een ruimte snel opwarmt",
    "These set how the boiler reacts for the whole house. Change one at a time, a little, and watch a few warm-ups before the next.": "Deze bepalen hoe de ketel reageert voor het hele huis. Verander er één tegelijk, een beetje, en kijk een paar opwarmingen aan voor de volgende.",
    "Home Assistant doesn't know the floor of these rooms yet.": "Home Assistant weet nog niet op welke verdieping deze ruimtes liggen.",
    "Home Assistant doesn't know your floors yet, so every room is on one floor.": "Home Assistant kent je verdiepingen nog niet, dus staan alle ruimtes op één verdieping.",
    "Set areas and floors": "Gebieden en verdiepingen instellen",
    "Show as tiles": "Als tegels tonen",
    "Show as a house": "Als huis tonen",
    Layout: "Indeling",
    Automatic: "Automatisch",
    Tiles: "Tegels",
    "Stripes: water flows": "Strepen: hier stroomt water",
    "No flow": "Geen stroming",
    "Flow: hotter is deeper red": "Aanvoer: hoe warmer, hoe roder",
    "Return: cooler is deeper blue": "Retour: hoe koeler, hoe blauwer",
    "Room on the wrong floor? How to set it up": "Staat een ruimte op de verkeerde verdieping? Zo stel je het in",
    "About this overview": "Over dit overzicht",
    "No reading": "Geen meting",
    "{room} has no reading": "Geen meting in {room}",
    "{n} rooms have no reading": "Geen meting in {n} ruimtes",
    "Its temperature is unknown, so it asks for nothing until there is a reading.": "De temperatuur is onbekend, dus de ruimte vraagt niets tot er weer een meting is.",
    "{room} is off.": "{room} is uit.",
    "{room} has no temperature reading; its target is {target}.": "{room} heeft geen temperatuurmeting; de doeltemperatuur is {target}.",
    "No room sensor · holds {temp} on the valve": "Geen temperatuursensor · houdt {temp} op de radiatorkraan",
    "No temperature · shut down": "Geen temperatuur · uitgeschakeld",
    "The room sensor has no reading: it holds {temp} on the valve's temperature, so it may end up cooler.": "De temperatuursensor meet niets: de ruimte houdt {temp} op de temperatuur van de radiatorkraan en kan daardoor koeler uitvallen.",
    "There is no temperature at all, so the room is shut down, without frost protection.": "Er is helemaal geen temperatuur, dus de ruimte is uitgeschakeld, zonder vorstbeveiliging.",
    "No room sensor reading in {rooms}: holding Eco on the valve's temperature.": "Geen meting van de temperatuursensor in {rooms}: Eco op de temperatuur van de radiatorkraan.",
    "No temperature at all in {rooms}: shut down, without frost protection.": "Helemaal geen temperatuur in {rooms}: uitgeschakeld, zonder vorstbeveiliging.",
    "No room sensor reading in {rooms}.": "Geen meting van de temperatuursensor in {rooms}."
  };

  // translations/ru.json
  var ru_default = {
    "Drives the boiler": "Управляет котлом",
    "Calls for heat": "Запросы на обогрев",
    "Heats along": "Обогрев включен",
    "{h} h {m} min": "{h} ч {m} мин",
    "{m} min": "{m} мин",
    Today: "Сегодня",
    "Nothing more changes today.": "Сегодня больше ничего не меняется.",
    "{room} waiting": "{room} ожидание",
    "{n} rooms waiting": "{n} комнат в ожидании",
    "Hot water": "Горячая вода",
    "Heating off": "Отопление выключено",
    "Heating off · nobody home": "Отопление выключено · никого нет дома",
    "Heating paused": "Отопление приостановлено",
    "{room} calls for heat": "{room} — включить отопление",
    "{n} rooms call for heat": "{n} комнатам нужно тепло",
    "{room} has no reading": "{room} не отображается",
    "{n} rooms have no reading": "{n} в комнатах нет показаний",
    "Not heating": "Отопление не работает",
    "All rooms at target": "Все комнаты в целевом объекте",
    "{n} days": "{n} дней",
    "{n} h": "{n} h",
    "Loading…": "Загрузка…",
    "Couldn't load the boiler history: {error}": "Не удалось загрузить историю работы котла: {error}",
    now: "сейчас",
    "Drag across the chart to zoom in, or ctrl + scroll.": "Перетащи курсор по графику, чтобы увеличить масштаб, или нажми Ctrl + прокрутка.",
    Earlier: "Ранее",
    Later: "Позже",
    "Whole period": "Весь период",
    "No burner history in the recorder.": "В регистраторе нет истории работы горелок.",
    "Drove the boiler: {rooms}": "Запустил котел: {rooms}",
    "No room drove the boiler": "Ни одна комната не управляла котлом",
    "Heated along: {rooms}": "Отопление включено: {rooms}",
    "On average {n} min a burn": "В среднем {n} мин на обогрев",
    "Burner on": "Горелка включена",
    "Central heating on": "Центральное отопление включено",
    "{sub}: short cycling. A lower flow limit can help.": "{sub}: частые включения-выключения. Помочь может установка более низкого предела расхода.",
    "Condensing {share} % of the heating time": "Конденсация {share} % времени отопления",
    "Return below {temp}°: cooler water saves gas": "Вернись ниже {temp}°: более прохладная вода экономит газ",
    "Return below {temp}°": "Вернуться вниз {temp}°",
    "Flow {n}° above return while heating": "Поток {n}° выше обратного трубопровода во время отопления",
    "A small spread: the water flows fast or the radiators take little heat": "Небольшой диапазон: вода течёт быстро или радиаторы почти не нагреваются",
    Flow: "Алгоритм работы",
    Return: "Назад",
    "Flow asked": "Вопрос о последовательности действий",
    Flame: "Flame",
    Demand: "Требования",
    "Floor pump": "Напольный насос",
    Modulation: "Модуляция",
    "Condensing below {temp}°": "Краткое изложение ниже {temp}°",
    "{n} start": "{n} начало",
    "{n} starts": "{n} начало",
    "Boiler fault": "Неисправность котла",
    "The boiler reports a fault. Check its display; heating may not work.": "Котел сигнализирует о неисправности. Проверь его дисплей; отопление может не работать.",
    Boiler: "Котел",
    "Open the overview": "Открой обзор",
    Schedule: "Расписание",
    "Guest mode": "Режим гостя",
    "Central heating switch is off": "Центральное отопление выключено",
    "thermostat offline": "термостат отключен",
    "boiler heating": "отопление с котлом",
    "boiler pumping": "насос котла",
    "boiler on for hot water": "включить котел для горячей воды",
    "boiler idle": "котел в режиме ожидания",
    "Heating for {room} may not work": "Отопление для {room} может не работать",
    "Heating may not work": "Отопление может не работать",
    "Thermostat offline": "Термостат не в сети",
    "{room} calls for heat · boiler status unknown": "{room} Требуется подогрев · состояние котла неизвестно",
    "Boiler status unknown": "Состояние котла неизвестно",
    "{kind} at {flow} L/min": "{kind} при {flow} л/мин",
    Suspended: "Приостановлено",
    "Schedules suspended, tap to resume": "Расписания приостановлены, нажми, чтобы возобновить",
    "Schedules on, tap to suspend": "Расписание включено, нажми, чтобы приостановить",
    "Guest · until {time}": "Гость · до {time}",
    "Guest · on": "Гость · включено",
    "Low CH pressure: {p} bar (min {min})": "Низкое давление в системе центрального отопления: {p} бар (мин. {min})",
    "High CH pressure: {p} bar (max {max})": "Высокое давление в системе центрального отопления: {p} бар (макс. {max})",
    "1 room without a schedule · holds {temp}°": "1 комната без расписания · температура {temp}°",
    "{n} rooms without a schedule · holds {temp}°": "{n} комнаты без расписания · температура {temp}°",
    Close: "Закрыть",
    "past the {time} change": "пропусти {time} изменение",
    "Schedule says {preset} until {time}": "В расписании указано: от {preset} до {time}",
    "Follows its schedule": "Работает по расписанию",
    "{preset} at {time}": "{preset} на {time}",
    "until {time}": "до {time}",
    "Keep this until": "Оставь так до тех пор, пока",
    "Next schedule change": "Следующее изменение расписания",
    "{n} hour": "{n} час",
    "{n} hours": "{n} часов",
    "Until I change it": "Пока я это не изменю",
    "schedule off for this room until Back to schedule": "Отключить расписание для этой комнаты до «Вернуться к расписанию»",
    "Keep when everyone is away": "Оставить включенным, когда всех нет дома",
    "Off: this change ends when the house goes away. On: for a visitor Home Assistant doesn't track.": "Выкл.: это изменение отключается, когда никого нет дома. Вкл.: для гостей, которых Home Assistant не отслеживает.",
    "Back to schedule": "Вернуться к расписанию",
    "Changed by hand until {time}, then {back}": "Изменено вручную до {time}, затем {back}",
    "Warms up when another room heats the boiler": "Нагревается, когда в другой комнате включается котел",
    "Scheduling off · you control it": "Отключение по расписанию · ты сам всё контролируешь",
    "the room setting": "Настройки комнаты",
    "Keep this for": "Сохрани это для",
    "no end: the room keeps this": "без конца: комната сохраняет это",
    "Then the room goes back to {back}. Above the room temperature turns the room on.": "Затем комната возвращается к {back}. Когда температура в комнате превышает заданную, отопление включается.",
    "Back now": "Вернуться",
    "Heat to {temp}°": "Нагреть до {temp}°",
    "Set {temp}°": "Установи {temp}°",
    "Lower target": "Более низкий уровень сложности",
    "Target temperature": "Заданная температура",
    "now {temp}°": "сейчас {temp}°",
    "Raise target": "Повысить цель",
    "Rooms without a schedule": "Комнаты без расписания",
    "Each holds the Temperature without schedule until you choose": "Каждый из них сохраняет температуру без расписания, пока ты не выберешь",
    "Make schedule": "Создать расписание",
    "Scheduling off": "Отключение расписания",
    "Make schedule starts with Eco, Warm 07:00 to 22:00, Eco, every day. Scheduling off: the room is yours, with presets and targets set by hand.": "Создай расписание, начинающееся с режима «Эко», затем «Тепло» с 07:00 до 22:00, снова «Эко», каждый день. Отключение расписания: комната в твоём распоряжении, с настройками и целевыми значениями, установленными вручную.",
    "Start with this day, every day; change it in the Week view later.": "Начни с сегодняшнего дня, каждый день; позже измени это в режиме просмотра «Неделя».",
    "{eco} until 07:00, {warm} until 22:00, then {eco2} again.": "{eco} до 07:00, {warm} до 22:00, а потом снова {eco2}.",
    Cancel: "Отменить",
    "Save schedule": "Сохранить расписание",
    "Someone is home": "Кто-то дома",
    "For visitors Home Assistant doesn't track. Presence is ignored and every room follows its schedule, as if you were home.": "Home Assistant не отслеживает посетителей. Их присутствие игнорируется, и каждая комната работает по своему расписанию, как будто ты дома.",
    Ends: "Конец",
    "Until I turn it off": "Пока я это не выключу",
    "stays on when you come home and leave again": "остаётся включённым, когда ты приходишь домой и снова уходишь",
    "At a set time": "В установленное время",
    "Turn off": "Выключить",
    Save: "Сохранить",
    "Start guest mode": "Включить гостевой режим",
    Colors: "Цвета",
    Title: "Заголовок",
    "Rooms (empty: all rooms of Cloudless Multiroom Thermostat)": "Комнаты (пусто: все комнаты в Cloudless Multiroom Thermostat)",
    "Show rooms that are off": "Показывать комнаты, в которых отопление выключено",
    "Central heating active": "Центральное отопление включено",
    "Hot water active": "Горячая вода включена",
    "Flame on": "Вперёд!",
    "Relative modulation level": "Относительный уровень модуляции",
    "Central heating enabled": "Центральное отопление включено",
    "CH water pressure": "Давление воды в системе центрального отопления",
    "Boiler fault indication": "Сигнализация неисправности котла",
    "Water flow (L/min, optional)": "Расход воды (л/мин, необязательно)",
    "Flow water temperature (Boiler view)": "Температура воды на выходе (вид «Бойлер»)",
    "Return water temperature (Boiler view)": "Температура обратного потока (вид «Котел»)",
    "Flow setpoint (Boiler view, optional)": "Заданное значение расхода (окно «Котел», опционально)",
    "Boiler view: hours of history (0: no Boiler view)": "Вид «Котел»: история за последние часы (0: вид «Котел» отсутствует)",
    "Low pressure threshold": "Низкий порог давления",
    "High pressure threshold": "Порог высокого давления",
    "Setpoint step": "Шаг заданного значения",
    "below 0°": "ниже 0°",
    "0–8°": "0–8°",
    "8–15°": "8–15°",
    "above 15°": "выше 15°",
    Now: "Теперь",
    "Progress to proven": "Статус: «Проверенный»",
    "No warm-up right now": "Сейчас обогрев не включен",
    "{room} warming up from {from}° to {to}° since {time}": "{room} нагревается с {from}° до {to}° с {time}",
    "{room} on target, watching the overshoot": "{room} на целевом значении, наблюдаем за перерегулированием",
    "PID advice: {advice}": "Совет по PID: {advice}",
    "Last night ended {n}° above the prediction": "Прошлой ночью температура оказалась на {n} градусов выше прогноза",
    "Last night ended {n}° below the prediction": "Прошлой ночью температура опустилась на {n} градусов ниже прогноза",
    "Night model: start the morning warm-up at {time}": "Ночной режим: запусти утренний прогрев в {time}",
    "Night model: {state}": "Ночной режим: {state}",
    proven: "проверенный",
    learning: "обучение",
    "Enough nights, not accurate enough yet": "Достаточно ночей, но пока не достаточно точно",
    "Enough data, not proven yet": "Данных достаточно, но пока не подтверждено",
    "Couldn't load the warm-ups: {error}": "Не удалось загрузить изображения: {error}",
    "No warm-ups recorded yet.": "Пока не зафиксировано ни одного «разогрева».",
    "Whole range": "Весь ассортимент",
    "Minutes to target vs outdoor °C": "Время до достижения заданной температуры по сравнению с температурой на улице в °C",
    "No warm-ups with an outdoor temperature yet.": "Пока нет данных о прогреве с учетом температуры на улице.",
    "{from}° to {to}° in {min} min": "От {from}° до {to}° за {min} мин",
    overshoot: "перерегулирование",
    "{n}° outside": "{n} ° на улице",
    "Not used": "Не используется",
    Model: "Модель",
    Colder: "Холоднее",
    Warmer: "Теплее",
    "Dashed line: what the model expects per outdoor band. Tap a dot for that warm-up.": "Пунктирная линия: что модель ожидает для каждого диапазона наружной температуры. Нажми на точку, чтобы запустить этот цикл прогрева.",
    "{n} not used, mostly: {reason}.": "{n} не используется, в основном: {reason}.",
    "Overshoot per warm-up: {room}": "Перегрев при прогреве: {room}",
    "Overshoot per warm-up": "Перегрев при прогреве",
    "No warm-ups with an overshoot yet.": "Пока что не было разогрева с перерегулированием.",
    "steady ±{n}°": "стабильная температура ±{n}°",
    "Since {name} {from} → {to}: {count}, average overshoot {avg}° (before: {before}°).": "С момента {name} {from} → {to}: {count}, средний перебор {avg}° (ранее: {before}°).",
    "Average overshoot {avg}° over {count}; steady is within ±{band}°.": "Среднее превышение {avg}° по сравнению с {count}; стабильное значение находится в пределах ±{band}°.",
    "PID check": "Проверка ПИД-регулятора",
    Older: "Старые версии",
    Newer: "Новые",
    "Night model: forecast vs morning": "Ночной режим: прогноз по сравнению с утром",
    "No predicted nights yet.": "Пока нет прогнозов на ночь.",
    "ended {n}° above the prediction": "закончилось {n}° выше прогноза",
    "ended {n}° below the prediction": "закончилось {n} на ° ниже прогноза",
    "to come": "будет позже",
    "Average error {avg}°, {where} the {target}° target. Worst night {worst}°.": "Средняя погрешность {avg}°, {where} по отношению к заданному значению {target}°. Самая холодная ночь {worst}°.",
    inside: "внутри",
    outside: "снаружи",
    "Above 0: ended warmer than predicted; below 0: colder.": "Выше 0: оказалось теплее, чем прогнозировалось; ниже 0: холоднее.",
    "{n} of {total} nights": "{n} из {total} ночей",
    "Heating curve: flow °C": "Кривая нагрева: температура подачи °C",
    "Not enough measurements of the flow yet.": "Пока недостаточно данных о расходе.",
    "flow {n}° at {out}° outside": "поток {n}° при {out}° на улице",
    "Not enough measurements for a line yet.": "Пока не хватает данных для построения линии.",
    "Estimated flow temperature the room holds at {out}° outside: about {n}°.": "Предполагаемая температура подачи в комнате при температуре на улице {out}°: около {n}°.",
    "{n} measurements": "{n} показания",
    Coast: "Побережье",
    "Top-ups": "Дополнения",
    "Predicted within": "Ожидается в течение",
    "What it learned": "Что он узнал",
    "{n} warm-up": "{n} разминка",
    "{n} warm-ups": "{n} разминка",
    "{n} top-up": "{n} пополнить",
    "{n} top-ups": "{n} пополнение счета",
    "Changed by hand, until {time}.": "Изменено вручную до {time}.",
    "Changed by hand, until you change it.": "Изменено вручную, пока ты это не изменишь.",
    "No room sensor reading in {rooms}: holding Eco on the valve's temperature.": "В {rooms} нет показаний датчика в комнате: на клапане установлен режим «Эко» по температуре.",
    "No temperature at all in {rooms}: shut down, without frost protection.": "В {rooms} температура вообще отсутствует: система выключена, без защиты от замерзания.",
    "No room sensor reading in {rooms}.": "В {rooms} нет показаний датчика в комнате.",
    "Bypass: this room is always open.": "Обход: в этой комнате всегда открыто.",
    "The room sensor has no reading: it holds {temp} on the valve's temperature, so it may end up cooler.": "Датчик в комнате не показывает значения: он фиксирует {temp} температуру на клапане, поэтому в комнате может оказаться прохладнее.",
    "There is no temperature at all, so the room is shut down, without frost protection.": "Температура вообще отсутствует, поэтому система в комнате отключена, без защиты от замерзания.",
    "The room is switched off.": "В комнате отопление выключено.",
    "A window or door is open, so this room pauses.": "Окно или дверь открыты, поэтому в этой комнате система приостанавливается.",
    "Paused by hand.": "Приостановлено вручную.",
    "Everyone is away, so this room pauses.": "Все ушли, поэтому в этой комнате система приостанавливается.",
    "Its preset means off in this room.": "Эта настройка означает, что в этой комнате отопление выключено.",
    "Off, but it heats to {temp} against frost.": "Выключено, но система подогревает до {temp}, чтобы не замерзло.",
    "Everyone is away: lowered to {temp}.": "Все ушли: температура снижена до {temp}.",
    "Waits for the sun before it warms up.": "Ждёт, пока солнце согреет.",
    "Started early, to be warm at {time}.": "Включай заранее, чтобы было тепло в {time}.",
    "{preset} from the schedule, until {time}.": "{preset} по расписанию, до {time}.",
    "{preset} from the schedule.": "{preset} из расписания.",
    "Scheduling is off: the temperature you set.": "Расписание отключено: температура, которую ты установил.",
    "No schedule yet: the temperature without a schedule.": "Пока нет расписания: температура без расписания.",
    "Schedules are suspended: the temperature without a schedule.": "Расписания приостановлены: температура без расписания.",
    "The schedules can't be read: the temperature without a schedule.": "Расписания не отображаются: температура без расписания.",
    Target: "Целевая аудитория",
    "It needs the most heat, so it drives the boiler.": "Здесь нужно больше всего тепла, поэтому он управляет котлом.",
    "Below target, so it asks for heat.": "Температура ниже заданной, поэтому система просит включить обогрев.",
    "It warms along while another room drives the boiler.": "В одной комнате становится теплее, пока в другой работает котел.",
    "Below target, but it never starts the boiler: it waits until another room heats.": "Температура ниже заданной, но котел так и не включается: он ждёт, пока нагреется другая комната.",
    "Warm enough: it asks for nothing.": "Достаточно тепло: больше ничего и не нужно.",
    "Its temperature is unknown, so it asks for nothing until there is a reading.": "Температура пока неизвестна, поэтому система ничего не запрашивает, пока не появится показание.",
    "While paused it asks for nothing.": "В режиме паузы ничего не запрашивает.",
    "While off it asks for nothing.": "Когда функция отключена, она ничего не запрашивает.",
    "{n}° short": "{n} ° коротко",
    "{n}° above": "{n} градусов выше",
    "At target": "Целевая аудитория",
    "The highest request, so it sets the water temperature.": "Самый высокий уровень запроса, поэтому он устанавливает температуру воды.",
    "Another room asks for warmer water.": "В другой комнате нужно повысить температуру воды.",
    "{p}° for the gap now, {i}° built up while short.": "{p} °C — текущая разница, {i} °C — разница, накопленная за короткий промежуток времени.",
    "Asks for no water now.": "Сейчас не нужно подавать воду.",
    Heat: "Отопление",
    "The heat source only knows on and off.": "Источник тепла умеет только включаться и выключаться.",
    "The boiler's thermostat works out how warm the water must be.": "Термостат котла сам определяет, какой должна быть температура воды.",
    "The boiler's status is unknown.": "Состояние котла неизвестно.",
    "The boiler makes hot water first.": "Котел сначала нагревает воду.",
    "The boiler isn't running for the rooms.": "Котел не работает в комнатах.",
    "The floor pump is off.": "Напольный насос выключен.",
    "Every valve in this room is closed.": "Все клапаны в этой комнате закрыты.",
    None: "Нет",
    Flows: "Алгоритмы",
    "No sensor for the water temperature.": "Датчика температуры воды нет.",
    "Measured at the boiler: every room gets the same water.": "Измерено на котле: в каждую комнату поступает одинаковая вода.",
    Off: "Выкл.",
    Need: "Требования",
    "Asks for water": "Запрашивает воду",
    "Water in → out": "Вода в → из",
    "{room} is off.": "{room} выключено.",
    "{room} is {now} and off.": "{room} — это {now} и выключено.",
    "{room} has no temperature reading; its target is {target}.": "{room} не показывает температуру; его цель — {target}.",
    "{room} is {now} and its target is {target}.": "{room} — это {now}, а его цель — {target}.",
    "It asks for water of {n}°.": "Он просит налить воду температурой {n}°.",
    "The boiler sends water of {n}° through its heaters.": "Котел пропускает воду температурой {n}° через нагреватели.",
    "Warm water flows through its heaters.": "Горячая вода течёт по нагревателям.",
    "Ready: stays warm with water of {flow}°.": "Готово: поддерживается температура воды {flow}°.",
    "Needs water of {ready}°. A heat pump works best at 45° or lower.": "Требуется вода температурой {ready}°. Тепловой насос работает лучше всего при температуре 45° или ниже.",
    "Radiator too small for water of 45°: it would need {factor} times the output.": "Радиатор слишком мал для воды температурой 45°: ему понадобится {factor}-кратная мощность.",
    "Needs water of more than 70°. A heat pump works best at 45° or lower.": "Требуется вода температурой выше 70°. Тепловой насос работает лучше всего при температуре 45° или ниже.",
    "Not enough measurements yet.": "Пока недостаточно данных.",
    "A bigger radiator, a fan on the radiator or better insulation helps.": "Поможет установить более мощный радиатор, вентилятор на радиаторе или улучшить теплоизоляцию.",
    "An estimate: not tested below 0° outside yet.": "Предположительно: пока не тестировалось при температуре на улице ниже 0°.",
    "How hard it heats for each degree a room is short": "Насколько сильно нагревается комната с каждым градусом — кратко",
    "How fast it adds heat while a room stays short": "Как быстро нагревается комната, когда в ней недостаточно тепла",
    "How much it holds back while a room warms up fast": "Насколько он снижает температуру, пока комната быстро нагревается",
    "{min} to {max}": "{min} до {max}",
    "These set how the boiler reacts for the whole house. Change one at a time, a little, and watch a few warm-ups before the next.": "Эти настройки определяют, как котел будет работать для всего дома. Меняй их по одной, понемногу, и посмотри, как дом прогревается, прежде чем менять следующую.",
    "On/off": "Вкл./выкл.",
    "OpenTherm Gateway": "Шлюз OpenTherm",
    Menu: "Меню",
    "Shadow mode: this shows what it would do, nothing is controlled.": "Режим «Shadow»: показывает, как всё будет работать, но ничего не управляется.",
    "Boiler PID": "ПИД-регулятор котла",
    Outdoor: "На улице",
    Pressure: "Давление",
    "Tap water": "Вода из-под крана",
    "Rooms asking": "Запрос о комнатах",
    "{n} of {total}": "{n} из {total}",
    "PID settings": "Настройки ПИД-регулятора",
    Control: "Управление",
    "Flow PID": "ПИД-регулирование потока",
    Offline: "В автономном режиме",
    Fault: "Неисправность",
    On: "На",
    Heating: "Отопление",
    Pumping: "Насосная система",
    Idle: "В режиме ожидания",
    "Burner off": "Горелка выключена",
    "Pumping to the rooms": "Подача тепла в комнаты",
    "Not pumping to the rooms": "Не подаётся тепло в комнаты",
    "Flow − return": "Подача — обратный трубопровод",
    "No flame or temperature sensors": "Без датчиков пламени или температуры",
    Condensing: "Конденсационный",
    yes: "да",
    no: "нет",
    "Hot water running": "Течёт горячая вода",
    "Hot water off": "Горячая вода выключена",
    "Flow limit": "Ограничение потока",
    "No rooms found": "Комнат не найдено",
    "Home Assistant doesn't know the floor of these rooms yet.": "Home Assistant пока не знает, на каком этаже находятся эти комнаты.",
    "Home Assistant doesn't know your floors yet, so every room is on one floor.": "Home Assistant пока не знает, сколько у тебя этажей, поэтому все комнаты находятся на одном этаже.",
    "Set areas and floors": "Укажи зоны и этажи",
    "Show as tiles": "Показать в виде плиток",
    "Show as a house": "Показать в виде дома",
    "Room on the wrong floor? How to set it up": "Комната на неправильном этаже? Как это настроить",
    "About this overview": "Об этом обзоре",
    "Flow: hotter is deeper red": "Схема: чем теплее, тем насыщеннее красный цвет",
    "Return: cooler is deeper blue": "Результат: охладитель — более насыщенный синий цвет",
    "Stripes: water flows": "Полосы: поток воды",
    "No flow": "Без схемы",
    "Set the temperature and for how long": "Установи температуру и время",
    "{n} · sets the flow": "{n} · устанавливает расход",
    "Flow request": "Запрос на схему",
    unavailable: "недоступно",
    open: "открыть",
    closed: "закрыто",
    running: "работает",
    off: "выкл.",
    "No room sensor: uses the TRV reading": "Если датчика в комнате нет: используются показания терморегулирующего клапана (TRV)",
    "No room sensor": "Нет датчика в комнате",
    "battery {n}%": "заряд батареи {n} %",
    "battery low": "заряд батареи низкий",
    History: "История",
    "Edit room": "Редактировать комнату",
    "What happens": "Что происходит",
    Devices: "Устройства",
    Settings: "Настройки",
    on: "на",
    suspended: "приостановлено",
    "no schedule": "без расписания",
    "can't be read": "не читается",
    "Drives the heat source": "Управляет источником тепла",
    "Heat pump readiness": "Готовность к работе с тепловым насосом",
    Layout: "Макет",
    Automatic: "Автоматический",
    House: "Дом",
    Tiles: "Плитки",
    "Flow water temperature": "Температура проточной воды",
    "Return water temperature": "Температура обратного трубопровода",
    "Outdoor temperature": "Температура на улице",
    Presets: "Пресеты",
    "Heating system": "Система отопления",
    "Tap a temperature to change it, or a preset to rename it, pick its colour or remove it. Not used means Off in that room.": "Нажми на значение температуры, чтобы изменить его, или на предустановку, чтобы переименовать её, выбрать цвет или удалить. «Не используется» означает, что в этой комнате отопление выключено.",
    "uses the system off temperature for every room": "использует температуру отключения системы для каждой комнаты",
    "+ Add preset": "+ Добавить предустановку",
    "Preset {n}": "Предустановка {n}",
    Unavailable: "Недоступно",
    "No reading": "Не читать",
    "Paused · window open": "Приостановлено · окно открыто",
    Away: "Вне дома",
    Paused: "Приостановлено",
    "Waits to heat along": "Ждёт, пока начнётся обогрев",
    Reached: "Достигнуто",
    "Pumping along": "Всё работает как надо",
    "Heating along": "Отопление",
    "Weekly run · valves and floor heating": "Еженедельный запуск · клапаны и теплый пол",
    "Valve exercise · open a few minutes": "Упражнение с клапаном · открыть на несколько минут",
    "Floor heating weekly run · a few minutes": "Еженедельный цикл работы теплого пола · несколько минут",
    "No room sensor · holds {temp} on the valve": "Нет датчика в комнате · на клапане отображается {temp}",
    "No temperature · shut down": "Температура отсутствует · отключить",
    "Bypass · always open": "Обход · всегда открыто",
    "Away · lowered to {temp}": "Вне дома · температура снижена до {temp}",
    "Frost guard · heats to {temp}": "Защита от замерзания · нагревается до {temp}",
    "Sun assist · {preset} waits, checks {time}": "Sun assist · {preset} ждёт, проверяет {time}",
    "Sun assist · {preset} waits": "Sun assist · {preset} ждёт",
    "Sun assist · reading the forecast": "Sun assist · просмотр прогноза погоды",
    "{preset} → Off (not used here)": "{preset} → Выкл. (здесь не используется)",
    "{preset} by {time} · warming up since {since}": "{preset} от {time} · нагревается с момента {since}",
    "{preset} by {time}": "{preset} от {time}",
    "starts {time}": "Начало {time}",
    "not learned yet": "ещё не выучил",
    Water: "Вода",
    "Cold water": "Холодная вода",
    "not used": "не используется",
    Temperature: "Температура",
    "Use here": "Используй здесь",
    Lower: "Низше",
    Raise: "Поднять",
    "Preset name": "Название пресета",
    "Preset colour": "Цвет по умолчанию",
    Remove: "Удалить",
    "Eco and Warm are built in: rename or recolour them, they can't be removed.": "Элементы «Eco» и «Warm» встроены: их можно переименовать или изменить цвет, но удалить их нельзя.",
    "A preset still used in a schedule can't be removed.": "Пресет, который всё ещё используется в расписании, удалить нельзя.",
    "One block for the whole day: split it to get a switch point you can move.": "Один блок на весь день: раздели его, чтобы получить точку переключения, которую можно перемещать.",
    From: "От",
    "Start 15 minutes earlier": "Начни на 15 минут раньше",
    "Start 15 minutes later": "Начни через 15 минут",
    To: "К",
    "End 15 minutes earlier": "Заканчивай на 15 минут раньше",
    "End 15 minutes later": "Закончи через 15 минут",
    "Warm by {time}": "Тепло от {time}",
    "Starts early, as late as the room's learned warm-up allows": "Начинается рано, но не позже, чем позволяет настроенный режим прогрева комнаты",
    Time: "Время",
    Preset: "Предустановка",
    "not used: Off": "не используется: Выкл.",
    "Warm by this time: the room starts early": "К этому времени уже тепло: комната начинает нагреваться рано",
    by: "Автор:",
    "Remove switch point": "Убрать точку переключения",
    "Room temperature": "Температура в комнате",
    "Targets can't be changed until this room has a schedule, or you take it over yourself.": "Настройки нельзя изменить, пока для этой комнаты не будет установлен график или пока ты сам не возьмёшь управление на себя.",
    "Turn heating on": "Включить отопление",
    "Heats along only: never starts the boiler. Tap to turn heating off": "Работает только в режиме обогрева: котел никогда не включается. Нажми, чтобы выключить отопление",
    "Turn heating off": "Выключить отопление",
    "Keep this until…": "Оставь так до…",
    "No schedule · holds {temp}": "Без расписания · содержит {temp}",
    "Schedules can't be read · holds {temp}": "Расписания не читаются · содержит {temp}",
    "Suspended · holds {temp}": "Приостановлено · удерживает {temp}",
    "Until {time}, then {back}": "До {time}, затем {back}",
    "Off until {time}, then {back}": "Выключено до {time}, затем {back}",
    "By hand until you change it": "Вручную, пока ты это не изменишь",
    "Off until you change it": "Отключено, пока ты это не изменишь",
    "Manual {temp}": "Руководство {temp}",
    "until you change it": "пока ты это не изменишь",
    "stays when away": "остаётся включённым, когда тебя нет дома",
    "{from} to {to}": "{from} до {to}",
    "Undo (Ctrl+Z)": "Отменить (Ctrl+Z)",
    Undo: "Отменить",
    "Redo (Ctrl+Y)": "Повторить (Ctrl+Y)",
    Redo: "Переделай",
    "Edit schedule": "Редактировать расписание",
    "{room} has no schedule": "{room} нет расписания",
    "Scheduling is off: the room keeps the temperature you set. Its last week is kept; turn scheduling on with it, or start over from the default week.": "Расписание отключено: в комнате поддерживается заданная тобой температура. Сохраняется расписание за последнюю неделю; включи расписание с этими настройками или начни с нуля, используя неделю по умолчанию.",
    "The room keeps the temperature you set. Make a schedule to start from the default week (Warm 07:00 to 22:00, Eco the rest of the day).": "В комнате будет поддерживаться заданная тобой температура. Составь расписание, начиная с недели по умолчанию («Тепло» с 07:00 до 22:00, «Эко» в остальное время суток).",
    "Nothing changes until you save.": "Ничего не изменится, пока ты не сохранишь.",
    "Use its last week": "Используй «прошлую неделю»",
    "Start from the default week": "Начни с недели по умолчанию",
    "heats along only": "отапливает только",
    "scheduling off": "отключение расписания",
    "{room} has no schedule yet: this is the default week. Save starts it.": "{room} пока не имеет расписания: это неделя по умолчанию. Нажми «Сохранить», чтобы запустить его.",
    "Scheduling is off for {room}: Save turns it on with this week.": "Расписание для {room} отключено: нажми «Сохранить», чтобы включить его на эту неделю.",
    "Unsaved changes in {room}.": "Несохранённые изменения в {room}.",
    "Save and switch": "Сохранить и переключить",
    Discard: "Отменить",
    Stay: "Оставайся",
    Room: "Комната",
    "not used · Off": "не используется · Выкл.",
    "At most {max} switch points per day: {days}": "Не более {max} точек переключения в день: {days}",
    "Painting {preset}: drag over a day, or down over more days": "График {preset}: перетащи курсор по одному дню или вниз по нескольким дням",
    "Drag a preset onto a day, or tap it and drag over the days": "Перетащи пресет на день или нажми на него и перетащи по дням",
    "Drag onto other days to copy": "Перетащи на другие дни, чтобы скопировать",
    "Drag a white switch point to change its time, or drag a block to move it. Tap a block to select it; tap it again to split it there. Drag a day's name onto other days to copy it. Everything snaps to 15 minutes.": "Перетащи белую точку переключения, чтобы изменить время, или перетащи блок, чтобы переместить его. Нажми на блок, чтобы выбрать его; нажми ещё раз, чтобы разделить его в этом месте. Перетащи название дня на другие дни, чтобы скопировать его. Всё выравнивается по 15-минутным интервалам.",
    "Selected block": "Выделенный блок",
    "Split block": "Разделенный блок",
    "Remove block": "Удалить блок",
    "Copy day to…": "Скопировать текст в…",
    "Switch points": "Точки переключения",
    "+ Add switch point": "+ Добавить точку переключения",
    "Also use for": "Также используй для",
    "{room} doesn't use {presets}: that becomes Off there.": "{room} не использует {presets}: там это будет «Выкл.».",
    "Copy schedule": "Расписание публикаций",
    "From {room} to": "От {room} до",
    "The rooms you pick get this week; their changes by hand end.": "Выбранные тобой комнаты будут включены в эту неделю; ручное изменение настроек для них завершено.",
    "Copy anyway": "Скопируй всё равно",
    Copy: "Текст",
    "Heats along only: never starts the boiler. The schedule sets what it heats to while another room heats.": "Обогревает только: никогда не запускает котел. Расписание определяет, до какой температуры обогревается комната, пока обогревается другая.",
    Mon: "Пн",
    Tue: "Вт",
    Wed: "Ср",
    Thu: "Чт",
    Fri: "Пт",
    Sat: "Сб",
    Sun: "Воскресенье",
    Monday: "Понедельник",
    Tuesday: "Вторник",
    Wednesday: "Среда",
    Thursday: "Четверг",
    Friday: "Пятница",
    Saturday: "Суббота",
    Sunday: "Воскресенье",
    "Shadow mode, day {day} of your trial: nothing is controlled. Tap for the report.": "Режим «Shadow», день {day} твоего пробного периода: ничего не управляется. Нажми, чтобы посмотреть отчёт.",
    "would start at the same time": "будут включаться одновременно",
    "would stop at the same time": "остановятся одновременно",
    "would start {t} earlier": "начиналось бы раньше {t}",
    "would start {t} later": "Позже начнётся {t}",
    "would stop {t} earlier": "{t} остановится раньше",
    "would stop {t} later": "позже остановится {t}",
    "{t} below target": "{t} ниже цели",
    "{t} over target, up to {max}°": "{t} выше заданного значения, до {max}°",
    "{t} heated while off": "{t} обогрев включен, хотя система выключена",
    "TRV target different for {t}": "Целевое значение TRV отличается для {t}",
    "TRV targets as it would set them": "Настройки терморегуляторов, как будто ты их сам устанавливаешь",
    "No comfort misses or overshoot": "Никаких перепадов комфорта или перегрева",
    "No sensor says when your heating is on, so only room temperatures are compared.": "Ни один датчик не показывает, когда включено отопление, поэтому сравниваются только температуры в комнатах.",
    "Add a flame or CH active sensor on the learning page, or use a thermostat that reports when it heats.": "Добавь датчик «flame» или «CH active» на странице обучения, либо используй термостат, который сообщает, когда начинает обогрев.",
    "Heating on {actual}, it would have asked for {shadow}": "Отопление включено {actual}, а здесь бы попросили {shadow}",
    "{n} burner starts, {rate} an hour": "{n} горелка запускается, {rate} через час",
    "{t} into closed valves": "{t} в закрытые клапаны",
    "{t} with nobody home": "{t}, когда никого нет дома",
    "On average it {timing}": "В среднем это {timing}",
    " and ": " и ",
    "Gas estimate once gas per degree-day is proven": "Расчёт расхода газа, как только будет подтверждена норма расхода «газ на градусо-день»",
    "Gas estimate after an hour of heating with a gas meter": "Примерная стоимость газа после часа отопления с учетом показаний газового счетчика",
    "the same gas": "тот же газ",
    "{n} m³ less gas": "{n} м³ газа меньше",
    "{n} m³ more gas": "{n} м³ газа больше",
    "Estimate: about {what}, from your {rate} m³ per hour of heating": "Расчет: примерно {what}, исходя из твоих {rate} м³ в час на отопление",
    "would heat": "будет отапливать",
    "your heating heated": "твое отопление работает",
    "Nothing yet": "Пока ничего",
    "Nothing says when your heating is on: add a CH active or burner flame sensor on the learning page": "Ничто не показывает, когда включено отопление: добавь датчик «CH active» или датчик пламени горелки на странице обучения",
    "The learning features are off: switch them on, so warm-ups are learned": "Функции обучения отключены: включи их, чтобы система запомнила настройки обогрева",
    "Ready for Control": "Готов к управлению",
    "Every room has learned its warm-up. Switch to Control in the Repairs of Home Assistant, or in the system's options.": "Каждая комната уже «запомнила» свою температуру нагрева. Перейди в раздел «Управление» в настройках Home Assistant или в параметрах системы.",
    "{n} of {needed} warm-ups learned": "{n} из {needed} изученных упражнений на разминку",
    "Before Control": "Перед управлением",
    Flags: "Флаги",
    "What it would have sent": "Что бы он отправил",
    "Measured: what your current heating did. Nothing is sent while in shadow mode; switch to Control in the system's options.": "Измерено: что сделала твоя текущая система отопления. В режиме «тени» данные не отправляются; переключись на режим «Управление» в настройках системы.",
    "Last {n} day, measured": "За последний {n} день, измерено",
    "Last {n} days, measured": "Последние {n} дней, по данным измерений",
    "No room has a schedule yet: Make schedule on a room first.": "Пока ни в одной комнате нет расписания: сначала создай расписание для комнаты.",
    "Edit {name}": "Редактировать {name}",
    "Tap a day to edit it. Away and open windows still win over the schedule.": "Нажми на день, чтобы отредактировать его. Статус «Вне дома» и открытые окна по-прежнему имеют приоритет над расписанием.",
    "Copy to room…": "Копировать в комнату…",
    "Turn schedule on": "Включить расписание",
    "Turn off schedule": "Отключить расписание",
    "Today · {day}": "Сегодня · {day}",
    "Coming up": "Скоро",
    "No schedule · holds {temp}°": "Без расписания · температура {temp}°",
    "Change by hand ends": "Изменения вручную заканчиваются",
    "Gas per degree-day": "Газ на градусо-день",
    "Night cooldown model": "Модель ночного охлаждения",
    "PID advice": "Советы по PID",
    "too short": "слишком коротко",
    "not the room to follow": "не та комната, за которой нужно следить",
    "another room took over": "другая комната взяла верх",
    "target changed by hand": "цель изменена вручную",
    "schedule changed": "расписание изменилось",
    "window open": "окно открыто",
    "long hot water run": "длинный пробег горячей воды",
    "target not reached": "цель не достигнута",
    "flow limit changed": "изменено ограничение расхода",
    "heating stopped": "отопление отключено",
    unknown: "неизвестно",
    "Not used: {reason}": "Не используется: {reason}",
    "Not used: {reason} and {n} more": "Не используется: {reason} и {n} и другие",
    "before 10:00": "до 10:00",
    "10:00 to 13:00": "С 10:00 до 13:00",
    "13:00 to 15:00": "С 13:00 до 15:00",
    "after 15:00": "после 15:00",
    Rooms: "Комнаты",
    Shadow: "Shadow",
    Week: "Неделя",
    Learning: "Обучение",
    "heating on while every valve was closed": "отопление было включено, хотя все клапаны были закрыты",
    "heating on with nobody home": "обогрев включен, когда никого нет дома",
    "Pressure warning": "Предупреждение о давлении",
    "Rooms in heat": "Отапливаемые комнаты",
    "Water flow": "Расход воды",
    "Accent (buttons, selection)": "Акценты (кнопки, выбор)",
    "Change by hand": "Измени вручную",
    "Zoom out": "Уменьшить масштаб"
  };

  // src/i18n.js
  var LANGS = { nl: nl_default, ru: ru_default };
  var lang = "en";
  function setLanguage(code) {
    const base = String(code || "en").toLowerCase().split(/[-_]/)[0];
    const next = LANGS[base] ? base : "en";
    const changed = next !== lang;
    lang = next;
    return changed;
  }
  var dateLocale = () => lang === "en" ? void 0 : lang;
  function tr(text, params) {
    const found = LANGS[lang] && LANGS[lang][text];
    const s = found || text;
    return params ? s.replace(/\{(\w+)\}/g, (m, k) => k in params ? String(params[k]) : m) : s;
  }
  var trMark = (text) => text;
  var trPlural = (n, one, many, params) => tr(n === 1 ? one : many, { ...params, n });

  // src/util.js
  var VERSION = "2.7.3";
  var INTEGRATION = "cloudless_multiroom_thermostat";
  var LEARN_KEYS = {
    learn_progress: "progress",
    learn_warm_up: "warm_up",
    learn_recommendation: "advice",
    learn_night_prediction: "night",
    learn_heat_up_model: "heatup",
    learn_hold_profile: "hold",
    learn_heating_curve: "curve",
    learn_boiler_min_power: "minpower",
    learning: "events"
  };
  var LEARN_FEATURES = [
    ["gas", trMark("Gas per degree-day")],
    ["night", trMark("Night cooldown model")],
    ["pid", trMark("PID advice")]
  ];
  var SKIP_TEXT = {
    too_short: trMark("too short"),
    other_room: trMark("not the room to follow"),
    winner_changed: trMark("another room took over"),
    target_changed: trMark("target changed by hand"),
    schedule_changed: trMark("schedule changed"),
    garden_doors: trMark("window open"),
    hot_water: trMark("long hot water run"),
    target_not_reached: trMark("target not reached"),
    max_ch_changed: trMark("flow limit changed"),
    heating_stopped: trMark("heating stopped")
  };
  var SKIP_ORDER = [
    "heating_stopped",
    "target_changed",
    "schedule_changed",
    "winner_changed",
    "garden_doors",
    "hot_water",
    "max_ch_changed",
    "other_room",
    "target_not_reached",
    "too_short"
  ];
  var HISTORY_DAYS = 14;
  var skipTexts = (reasons) => {
    const rank = (x) => {
      const i = SKIP_ORDER.indexOf(x);
      return i < 0 ? SKIP_ORDER.length : i;
    };
    return [...reasons].sort((a, b) => rank(a) - rank(b)).map((x) => SKIP_TEXT[x] ? tr(SKIP_TEXT[x]) : String(x).replace(/_/g, " "));
  };
  var mainSkip = (reasons) => skipTexts(reasons)[0] || tr("unknown");
  var skipText = (reasons) => {
    const texts = skipTexts(reasons);
    if (texts.length < 2) return tr("Not used: {reason}", { reason: texts[0] || tr("unknown") });
    return `${tr("Not used: {reason} and {n} more", { reason: texts[0], n: texts.length - 1 })} (${texts.join(", ")})`;
  };
  var HOLD_BLOCKS = [
    ["0_10", trMark("before 10:00")],
    ["10_13", trMark("10:00 to 13:00")],
    ["13_15", trMark("13:00 to 15:00")],
    ["15_24", trMark("after 15:00")]
  ];
  var TABS = [
    ["rooms", trMark("Rooms")],
    ["shadow", trMark("Shadow")],
    ["today", trMark("Today")],
    ["week", trMark("Week")],
    ["learning", trMark("Learning")],
    ["boiler", trMark("Boiler")]
  ];
  var SHADOW_FLAGS = {
    closed_valves: trMark("heating on while every valve was closed"),
    nobody_home: trMark("heating on with nobody home")
  };
  var ROLES = ["winner", "passenger", "calls_for_heat", "waiting", "reached", "paused", "off"];
  var DEFAULTS = {
    title: trMark("Heating"),
    // null: every room climate of the integration, sorted by name.
    thermostats: null,
    boiler: "binary_sensor.main_thermostat_central_heating_active",
    hot_water: "binary_sensor.main_thermostat_domestic_hot_water_active",
    flame: "binary_sensor.diyless_thermostat_flame_on",
    modulation: "sensor.thermostat_relative_modulation_level",
    ch_enabled: "switch.main_thermostat_central_heating_enabled",
    pressure: "sensor.thermostat_water_pressure_in_ch_circuit",
    pressure_min: 1.4,
    pressure_max: 2.7,
    fault: "binary_sensor.main_thermostat_fault_indication",
    // Optional water meter in L/min; null hides the flow entirely.
    water_flow: null,
    // Boiler view: flow and return water temperature, and how many hours back (0 or null: no Boiler view).
    flow_temp: "sensor.thermostat_water_temperature",
    return_temp: "sensor.thermostat_return_water_temperature",
    // What the flow was asked to be, e.g. the integration's flow setpoint (Flow from the integration).
    flow_setpoint: "number.thermostat_central_heating_flow_setpoint",
    history_hours: 24,
    step: null,
    on_mode: null,
    show_off: true,
    // Any CSS color ("#ff9800", "orange", "var(--orange-color)") or [r, g, b].
    // Unset keys keep the defaults in COLORS.
    colors: null
  };
  var BOILER_FROM_INTEGRATION = ["flow_temp", "return_temp", "flow_setpoint"];
  var COLORS = {
    heating: ["--hc-fire", "#ff5722"],
    hot_water: ["--hc-dhw", "var(--amber-color, #ffb300)"],
    pumping: ["--hc-pump", "var(--disabled-color, #9e9e9e)"],
    idle: ["--hc-idle", "var(--disabled-color, #9e9e9e)"],
    offline: ["--hc-offline", "var(--disabled-color, #9e9e9e)"],
    fault: ["--hc-err", "var(--error-color, #db4437)"],
    warning: ["--hc-warn", "var(--error-color, #db4437)"],
    room: ["--hc-heat", "var(--state-climate-heat-color, #ff8100)"],
    water: ["--hc-water", "var(--light-blue-color, #03a9f4)"],
    // Primary buttons, selection and focus in the card and its dialogs
    accent: ["--hc-accent", "#ff8100"],
    // Changes by hand that expire, on rows and the today strip
    override: ["--hc-override", "#ffb26b"]
  };
  var COLOR_LABELS = {
    heating: trMark("Heating"),
    hot_water: trMark("Hot water"),
    pumping: trMark("Pumping"),
    idle: trMark("Idle"),
    offline: trMark("Offline"),
    fault: trMark("Fault"),
    warning: trMark("Pressure warning"),
    room: trMark("Rooms in heat"),
    water: trMark("Water flow"),
    accent: trMark("Accent (buttons, selection)"),
    override: trMark("Change by hand")
  };
  var PRESET_COLORS = { eco: "#2f8f83", warm: "#ff8100", off: "#3d3d3d" };
  var PALETTE = ["#9b8bd6", "#5c9ded", "#d6a23a", "#c76fa8", "#6fbf73", "#e07a5f", "#8d99ae", "#4db6ac"];
  var SUN = "#f5c242";
  var cssColor = (v) => {
    if (Array.isArray(v) && v.length === 3 && v.every((n) => num(n) !== null)) return `rgb(${v.map(Number).join(",")})`;
    return typeof v === "string" && v.trim() ? v.trim() : null;
  };
  var BAD = ["unknown", "unavailable", "none", ""];
  var num = (v) => v === void 0 || v === null || v === "" || isNaN(Number(v)) ? null : Number(v);
  var fmt = (v, d = 1) => num(v) === null ? "--" : Number(v).toFixed(d);
  var esc = (s) => String(s).replace(/[&<>"']/g, (ch) => `&#${ch.charCodeAt(0)};`);
  var pad = (n) => String(n).padStart(2, "0");
  var hhmm = (iso) => {
    const d = iso ? new Date(iso) : null;
    return d && !isNaN(d.getTime()) ? `${pad(d.getHours())}:${pad(d.getMinutes())}` : "";
  };
  var minutes = (t) => {
    const [h, m] = String(t).split(":").map(Number);
    return h * 60 + m;
  };
  var typedTemp = (text) => num(String(text).replace(",", ".").replace(/[°\s]/g, ""));
  function holdRepeat(btn, step) {
    if (!btn) return;
    let timer = null;
    let n = 0;
    const stop = () => {
      if (timer === null) return;
      clearTimeout(timer);
      timer = null;
      window.removeEventListener("pointerup", stop);
      window.removeEventListener("pointercancel", stop);
    };
    const tick = () => {
      if (btn.disabled) return stop();
      step();
      n++;
      timer = setTimeout(tick, n < 8 ? 150 : n < 24 ? 80 : 40);
    };
    btn.addEventListener("pointerdown", (ev) => {
      if (ev.button !== void 0 && ev.button !== 0 || btn.disabled) return;
      ev.preventDefault();
      stop();
      n = 0;
      step();
      timer = setTimeout(tick, 450);
      window.addEventListener("pointerup", stop);
      window.addEventListener("pointercancel", stop);
    });
    btn.addEventListener("contextmenu", (ev) => ev.preventDefault());
    btn.addEventListener("click", (ev) => {
      if (ev.detail === 0) step();
    });
  }
  function presetMap(a) {
    const out = { off: { name: tr("Off"), color: PRESET_COLORS.off, temperature: null } };
    (a.presets || []).forEach((p, i) => {
      out[p.id] = {
        name: p.name,
        color: p.color || PRESET_COLORS[p.id] || PALETTE[(i - 2 + PALETTE.length) % PALETTE.length],
        temperature: p.temperature
      };
    });
    return out;
  }

  // src/schedule-model.js
  var ALONG_TEXT = trMark(
    "Heats along only: never starts the boiler. The schedule sets what it heats to while another room heats."
  );
  var DAY_NAMES = [
    trMark("Mon"),
    trMark("Tue"),
    trMark("Wed"),
    trMark("Thu"),
    trMark("Fri"),
    trMark("Sat"),
    trMark("Sun")
  ];
  var DAYS_FULL = [
    trMark("Monday"),
    trMark("Tuesday"),
    trMark("Wednesday"),
    trMark("Thursday"),
    trMark("Friday"),
    trMark("Saturday"),
    trMark("Sunday")
  ];
  var dayNames = () => DAY_NAMES.map((n) => tr(n));
  var daysFull = () => DAYS_FULL.map((n) => tr(n));
  var MAX_POINTS = 12;
  var SNAP = 15;
  var hm = (m) => `${pad(Math.floor(m / 60))}:${pad(m % 60)}`;
  var snap = (m) => Math.round(m / SNAP) * SNAP;
  function carriedPreset(week, day) {
    for (let back = 1; back <= 7; back++) {
      const pts = week && week[(day - back + 7) % 7] || [];
      if (pts.length && pts[pts.length - 1].preset) return pts[pts.length - 1].preset;
    }
    return null;
  }
  function dayBlocks(week, day, fallback) {
    const pts = (week && week[day] || []).map((p) => [minutes(p.time), p.preset, p.mode === "by"]);
    if (!pts.length || pts[0][0] > 0) pts.unshift([0, carriedPreset(week, day) || (pts[0] ? pts[0][1] : fallback)]);
    return pts.map(([start, preset, by], i) => {
      const b = [start, i + 1 < pts.length ? pts[i + 1][0] : 1440, preset];
      if (by) b.push(true);
      return b;
    });
  }
  var weekBlocks = (week) => Array.from({ length: 7 }, (_, day) => merge(dayBlocks(week, day, "eco")));
  function merge(blocks) {
    const out = [];
    blocks.filter(([a, e]) => e > a).forEach((b) => {
      const last = out[out.length - 1];
      if (last && last[2] === b[2]) last[1] = b[1];
      else out.push(b.slice());
    });
    return out;
  }
  function paint(blocks, from, to, preset, by = false) {
    const out = [];
    blocks.forEach((b) => {
      const [a, e, p] = b;
      if (e <= from || a >= to) out.push(b.slice());
      else {
        if (a < from) out.push([a, from, ...b.slice(2)]);
        if (e > to) out.push([to, e, p]);
      }
    });
    out.push(by ? [from, to, preset, true] : [from, to, preset]);
    out.sort((x, y) => x[0] - y[0]);
    return merge(out);
  }
  function moveBoundary(blocks, k, to) {
    const out = blocks.map((b) => b.slice());
    if (k <= 0 || k >= out.length) return out;
    const v = Math.min(Math.max(to, out[k - 1][0]), out[k][1]);
    out[k - 1][1] = v;
    out[k][0] = v;
    return merge(out);
  }
  function moveBlock(blocks, i, start) {
    const [a, e, p, by] = blocks[i];
    const len = e - a;
    const from = Math.min(Math.max(start, 0), 1440 - len);
    const base = blocks.map((b) => b.slice());
    if (base.length > 1) {
      base[i][2] = i > 0 ? base[i - 1][2] : base[i + 1][2];
      base[i].length = 3;
    }
    return paint(merge(base), from, from + len, p, by);
  }
  function splitAt(blocks, i, m, other) {
    const [a, e] = blocks[i];
    if (e - a < 2 * SNAP) return blocks.map((b) => b.slice());
    const at = Math.min(e - SNAP, Math.max(a + SNAP, snap(m)));
    return paint(blocks, at, e, other);
  }
  var DEFAULT_DAY = [
    { time: "00:00", preset: "eco" },
    { time: "07:00", preset: "warm" },
    { time: "22:00", preset: "eco" }
  ];
  var defaultWeek = () => Array.from({ length: 7 }, () => DEFAULT_DAY.map((p) => ({ ...p })));
  var toWeek = (days) => days.map(
    (blocks) => merge(blocks).map(([a, , p, by]) => ({ time: hm(a), preset: p, ...by ? { mode: "by" } : {} }))
  );
  function todayBlocks(week, now = /* @__PURE__ */ new Date()) {
    if (!Array.isArray(week) || week.length !== 7) return [];
    return dayBlocks(week, (now.getDay() + 6) % 7, void 0);
  }
  var degrees = (v) => `${fmt(v, 1).replace(/\.0$/, "")}°`;
  var pick = (choices, fallback) => choices.find((c) => c.when) || fallback;

  // src/zoom.js
  var WHEEL_ZOOM = 1.25;
  var TAP_PX = 8;
  function clampRange(a, b, lo, hi, min) {
    const w = Math.max(b - a, min);
    if (w >= hi - lo) return null;
    const s = Math.min(Math.max(a, lo), hi - w);
    return [s, s + w];
  }
  function zoomStep(win, [lo, hi], z) {
    const [a, b] = win || [lo, hi];
    const w = b - a;
    const moves = { left: [a - w / 2, b - w / 2], right: [a + w / 2, b + w / 2], out: [a - w / 2, b + w / 2] };
    return z === "reset" ? null : moves[z];
  }
  function zoomBarHtml(text, names, whole) {
    const btn = (z, icon, label) => `<button class="zb" data-z="${esc(z)}" title="${esc(label)}" aria-label="${esc(label)}"><ha-icon icon="${esc(icon)}"></ha-icon></button>`;
    return `<div class="bzoom"><span>${esc(text)}</span>${btn("left", "mdi:chevron-left", names[0])}${btn("right", "mdi:chevron-right", names[1])}${btn("out", "mdi:magnify-minus-outline", tr("Zoom out"))}${btn("reset", "mdi:arrow-expand-horizontal", whole)}</div>`;
  }
  function bindDragZoom(el, { span, onZoom, onTap }) {
    const valueAt = (x) => {
      const [a, b] = span();
      const r = el.getBoundingClientRect();
      return a + (r.width ? Math.min(1, Math.max(0, (x - r.left) / r.width)) : 0) * (b - a);
    };
    let start = null;
    let dragged = false;
    const sel = document.createElement("div");
    sel.className = "bsel";
    el.addEventListener("pointerdown", (ev) => {
      start = ev.clientX;
      dragged = false;
    });
    el.addEventListener("pointermove", (ev) => {
      if (start === null) return;
      if (!dragged && Math.abs(ev.clientX - start) >= TAP_PX) {
        dragged = true;
        if (el.setPointerCapture && ev.pointerId !== void 0) el.setPointerCapture(ev.pointerId);
      }
      const r = el.getBoundingClientRect();
      sel.style.left = `${Math.min(start, ev.clientX) - r.left}px`;
      sel.style.width = `${Math.abs(ev.clientX - start)}px`;
      if (!sel.parentNode) el.appendChild(sel);
    });
    el.addEventListener("pointerup", (ev) => {
      if (start === null) return;
      const x0 = start;
      start = null;
      sel.remove();
      if (Math.abs(ev.clientX - x0) < TAP_PX) {
        if (onTap) onTap();
      } else onZoom([valueAt(Math.min(x0, ev.clientX)), valueAt(Math.max(x0, ev.clientX))]);
    });
    el.addEventListener("pointercancel", () => {
      start = null;
      dragged = false;
      sel.remove();
    });
    el.addEventListener(
      "click",
      (ev) => {
        if (!dragged) return;
        dragged = false;
        ev.stopPropagation();
        ev.preventDefault();
      },
      true
    );
    el.addEventListener("wheel", (ev) => {
      if (!ev.ctrlKey && !ev.metaKey) return;
      ev.preventDefault();
      const [a, b] = span();
      const at = valueAt(ev.clientX);
      const f = ev.deltaY > 0 ? WHEEL_ZOOM : 1 / WHEEL_ZOOM;
      onZoom([at - (at - a) * f, at + (b - at) * f]);
    });
  }

  // src/boiler-model.js
  var BOILER_REFRESH_MS = 5 * 60 * 1e3;
  var BOILER_PERIODS = [6, 24, 72, 168];
  var BOILER_MIN_ZOOM_MS = 10 * 60 * 1e3;
  function clampView(a, b, t0, t1) {
    return clampRange(a, b, t0, t1, BOILER_MIN_ZOOM_MS);
  }
  var CONDENSING_RETURN = 55;
  var SHORT_BURN_MIN = 10;
  var SHORT_CYCLE_STARTS = 6;
  var ROOM_LANES = [
    ["winner", trMark("Drives the boiler")],
    ["calls_for_heat", trMark("Calls for heat")],
    ["passenger", trMark("Heats along")]
  ];
  var BOILER_SERIES = [
    "flow",
    "ret",
    "set",
    "fire",
    "dhw",
    "dem",
    "pump",
    "mod",
    "cond",
    "winner",
    "calls_for_heat",
    "passenger"
  ];
  function histPoints(list, pick2 = (p) => p.s) {
    return (list || []).map((p) => [Math.round(Number(p.lu ?? p.lc) * 1e3), String(pick2(p))]).filter(([t]) => !isNaN(t)).sort((a, b) => a[0] - b[0]);
  }
  function histSpans(points, t0, t1) {
    const out = [];
    points.forEach(([t, s], i) => {
      const a = Math.max(t, t0);
      const b = Math.min(i + 1 < points.length ? points[i + 1][0] : t1, t1);
      if (b > a) out.push([a, b, s]);
    });
    return out;
  }
  function walkSpans(series, t0, t1, fn) {
    const cuts = [.../* @__PURE__ */ new Set([t0, t1, ...series.flat().flatMap(([a, b]) => [a, b])])].sort((a, b) => a - b);
    const idx = series.map(() => 0);
    for (let i = 0; i < cuts.length - 1; i++) {
      const a = cuts[i];
      const states = series.map((sp, k) => {
        while (idx[k] < sp.length && sp[idx[k]][1] <= a) idx[k]++;
        const cur = sp[idx[k]];
        return cur && cur[0] <= a ? cur[2] : void 0;
      });
      fn(a, cuts[i + 1], states);
    }
  }
  function spansByValue(spans) {
    const out = {};
    spans.forEach(([a, b, v]) => addSpan(out[v] = out[v] || [], a, b));
    return out;
  }
  var spanMs = (spans) => (spans || []).reduce((sum, [a, b]) => sum + (b - a), 0);
  function unionSpans(lists) {
    const out = [];
    lists.flat().sort((x, y) => x[0] - y[0]).forEach(([a, b]) => {
      const last = out[out.length - 1];
      if (last && a <= last[1]) last[1] = Math.max(last[1], b);
      else out.push([a, b]);
    });
    return out;
  }
  function addSpan(spans, a, b) {
    const last = spans[spans.length - 1];
    if (last && last[1] === a) last[1] = b;
    else spans.push([a, b]);
  }
  function duration(ms) {
    const m = Math.round(ms / 6e4);
    return m >= 60 ? tr("{h} h {m} min", { h: Math.floor(m / 60), m: pad(m % 60) }) : tr("{m} min", { m });
  }
  function addHeating(st, ms, flow, ret) {
    st.heatMs += ms;
    const r = num(ret);
    const f = num(flow);
    if (r === null) return;
    st.retMs += ms;
    if (r < CONDENSING_RETURN) st.condMs += ms;
    if (f === null) return;
    st.dtMs += ms;
    st.dtSum += (f - r) * ms;
  }
  function boilerStats(sp, t0, t1) {
    const st = { burn: [], dem: [], dhw: [], starts: 0, heatMs: 0, retMs: 0, condMs: 0, dtMs: 0, dtSum: 0 };
    const hasFlame = sp.flame.length > 0;
    let wasOn = null;
    walkSpans([sp.boiler, sp.flame, sp.hot_water, sp.flow_temp, sp.return_temp], t0, t1, (a, b, s) => {
      const [ch, fl, dhw, flow, ret] = s;
      const known = hasFlame ? fl !== void 0 : ch !== void 0;
      const on = (hasFlame ? fl : ch) === "on";
      if (on && wasOn === false) st.starts++;
      if (known) wasOn = on;
      if (ch === "on") addSpan(st.dem, a, b);
      if (!on) return;
      addSpan(st.burn, a, b);
      if (dhw === "on") addSpan(st.dhw, a, b);
      else addHeating(st, b - a, flow, ret);
    });
    st.burnMs = spanMs(st.burn);
    return st;
  }
  function linePath(points, t0, t1, lo, hi, H, skipZero = false) {
    const x = (t) => ((Math.min(t1, Math.max(t, t0)) - t0) / (t1 - t0) * 100).toFixed(2);
    let d = "";
    let pen = false;
    points.forEach(([t, s]) => {
      const v = num(s);
      if (pen) d += `H${x(t)}`;
      if (v === null || skipZero && v <= 0 || t > t1) {
        pen = false;
        return;
      }
      const y = (H - (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo) * H).toFixed(2);
      d += pen ? `V${y}` : `M${x(t)} ${y}`;
      pen = true;
    });
    return pen ? `${d}H100` : d;
  }
  function isTopUp(r) {
    if (r.kind) return r.kind === "top_up";
    return num(r.target) !== null && num(r.start_temp) !== null && r.target - r.start_temp < 0.5;
  }
  function dayTime(iso) {
    const d = new Date(iso);
    if (isNaN(d.getTime())) return "";
    const day = d.toDateString() === (/* @__PURE__ */ new Date()).toDateString() ? tr("Today") : `${d.toLocaleDateString(dateLocale(), { weekday: "short" })} ${d.getDate()}`;
    return `${day} ${hhmm(iso)}`;
  }
  function comingHtml(coming) {
    coming.sort((x, y) => x.at - y.at);
    const grouped = [];
    coming.forEach((c) => {
      const same = grouped.find((g) => g.at === c.at && g.text === c.text);
      if (same) same.room += `, ${c.room}`;
      else grouped.push({ ...c });
    });
    if (!grouped.length) return `<div class="hint">${esc(tr("Nothing more changes today."))}</div>`;
    return grouped.slice(0, 6).map(
      (c) => `<div class="citem"><b>${hm(c.at)}</b><i style="background:${esc(c.color)}"></i><span>${esc(c.room)}<small>${esc(c.text)}</small></span></div>`
    ).join("");
  }
  var isOnState = (state) => !!state && state.state === "on";
  var isOffState = (state) => !!state && state.state === "off";
  var isBad = (state) => !!state && BAD.includes(state.state);
  var roomsText = (list, one, many) => list.length === 1 ? tr(one, { room: list[0].label }) : tr(many, { n: list.length });
  function idleSub(h, activity) {
    const note = !h.chOff && !h.calling.length && h.waiting.length ? roomsText(h.waiting, trMark("{room} waiting"), trMark("{n} rooms waiting")) : "";
    return [activity.charAt(0).toUpperCase() + activity.slice(1), note].filter(Boolean).join(" · ");
  }
  function idleHeadline(b, h) {
    if (b.dhw) return tr("Hot water");
    if (!h.anyHeat || h.chOff) return tr("Heating off");
    if (h.awayAll) return tr("Heating off · nobody home");
    if (h.allPaused) return tr("Heating paused");
    if (h.calling.length) return roomsText(h.calling, trMark("{room} calls for heat"), trMark("{n} rooms call for heat"));
    if (h.unread.length) return roomsText(h.unread, trMark("{room} has no reading"), trMark("{n} rooms have no reading"));
    return h.waiting.length ? tr("Not heating") : tr("All rooms at target");
  }

  // src/boiler.js
  var BoilerMixin = {
    // Flow, return and flow setpoint the integration knows (the learning page, Flow from the integration),
    // for the options the card config leaves out; the card options still win (#343).
    _boilerFromIntegration() {
      if (!this._config || !this._hass) return;
      const ents = this._hass.entities || {};
      const winner = Object.keys(ents).find(
        (k) => ents[k].platform === INTEGRATION && ents[k].translation_key === "winner" && k.startsWith("sensor.")
      );
      const known = winner && this._state(winner) && this._state(winner).attributes.boiler_entities || {};
      BOILER_FROM_INTEGRATION.forEach((k) => {
        if (this._own[k] === void 0) this._config[k] = known[k] || DEFAULTS[k];
      });
    },
    // The boiler entities the Boiler view draws, that exist in Home Assistant (none: no Boiler view).
    _boilerEntities() {
      const c = this._config;
      if (!(num(c.history_hours) > 0)) return [];
      const keys = ["boiler", "flame", "hot_water", "flow_temp", "return_temp", "flow_setpoint", "modulation"];
      return [...new Set(keys.map((k) => c[k]).filter((id) => id && this._state(id)))];
    },
    // The floor heating pumps of the rooms (#443): the pump entity each room climate lists in its devices
    // attribute, that exists in Home Assistant.
    _pumpEntities() {
      const ids = this._rooms().map((r) => {
        const s = this._state(r.entity);
        const d = s && s.attributes && s.attributes.devices;
        return d && d.pump;
      }).filter((id) => id && this._state(id));
      return [...new Set(ids)];
    },
    // The time any room's floor pump is on over [t0, t1] as merged spans in stats.pump; pts.pump says
    // whether there is any (the legend shows the item then).
    _addPumps(stats, pts, data, t0, t1) {
      const on = this._pumpEntities().filter((id) => data[id]).map((id) => spansByValue(histSpans(histPoints(data[id]), t0, t1)).on || []);
      stats.pump = unionSpans(on);
      pts.pump = stats.pump.length ? [[0, "on"]] : [];
    },
    // Hours shown: the period picked in the view, else history_hours.
    _boilerHours() {
      return this._boilerPick || num(this._config.history_hours);
    },
    // The boiler entities over the period, from the recorder. Fetched when the view opens, when the period
    // changes and every few minutes while it stays open.
    async _fetchBoiler(ids) {
      const end = Date.now();
      const start = end - this._boilerHours() * 36e5;
      this._boilerAt = end;
      const ask = (entityIds, attributes) => entityIds.length ? this._hass.callWS({
        type: "history/history_during_period",
        start_time: new Date(start).toISOString(),
        end_time: new Date(end).toISOString(),
        entity_ids: entityIds,
        minimal_response: !attributes,
        no_attributes: !attributes,
        significant_changes_only: false
      }) : Promise.resolve({});
      const rooms = this._rooms().map((r) => r.entity);
      try {
        const [res, roomRes] = await Promise.all([ask([...ids, ...this._pumpEntities()], false), ask(rooms, true)]);
        this._boilerHist = { start, end, data: res || {}, rooms: roomRes || {} };
      } catch (err) {
        this._boilerHist = { error: err && err.message || String(err) };
      }
      this._boilerKey = null;
      if (this._view === "boiler") this._renderBoiler();
    },
    _renderBoiler() {
      const ids = this._boilerEntities();
      const idsKey = JSON.stringify([ids, this._rooms().map((r) => r.entity), this._pumpEntities(), this._boilerHours()]);
      if (idsKey !== this._boilerIds || !this._boilerAt || Date.now() - this._boilerAt > BOILER_REFRESH_MS) {
        if (idsKey !== this._boilerIds) {
          this._boilerHist = null;
          this._boilerView = null;
        }
        this._boilerIds = idsKey;
        this._fetchBoiler(ids);
      }
      const key = JSON.stringify([
        idsKey,
        this._boilerHist && (this._boilerHist.end || this._boilerHist.error),
        this._boilerView
      ]);
      if (key === this._boilerKey) return;
      this._boilerKey = key;
      const box = this._el.boilv;
      this._boilerHide = this._boilerHide || /* @__PURE__ */ new Set();
      box.innerHTML = this._boilerPeriods() + this._boilerHtml();
      box.querySelectorAll("[data-e]:not(.bchart)").forEach((el) => el.addEventListener("click", () => this._moreInfo(el.dataset.e)));
      this._bindBoilerCharts(box);
      box.querySelectorAll("[data-z]").forEach((el) => el.addEventListener("click", () => this._boilerZoom(el.dataset.z)));
      box.querySelectorAll(".lg").forEach(
        (el) => el.addEventListener("click", () => {
          const k = el.dataset.k;
          if (this._boilerHide.has(k)) this._boilerHide.delete(k);
          else this._boilerHide.add(k);
          this._applyBoilerHide();
        })
      );
      this._applyBoilerHide();
      box.querySelectorAll("[data-h]").forEach(
        (el) => el.addEventListener("click", () => {
          this._boilerPick = Number(el.dataset.h);
          this._boilerView = null;
          this._renderBoiler();
        })
      );
    },
    _boilerPeriods() {
      const cur = this._boilerHours();
      const hours = [.../* @__PURE__ */ new Set([...BOILER_PERIODS, num(this._config.history_hours)])].sort((a, b) => a - b);
      const name = (h) => h % 24 === 0 && h > 24 ? tr("{n} days", { n: h / 24 }) : tr("{n} h", { n: h });
      return `<div class="chips">${hours.map((h) => `<button class="chip${h === cur ? " on" : ""}" data-h="${esc(h)}">${name(h)}</button>`).join("")}</div>`;
    },
    _boilerHtml() {
      const h = this._boilerHist;
      if (!h) return `<div class="hint">${esc(tr("Loading…"))}</div>`;
      if (h.error)
        return `<div class="hint">${esc(tr("Couldn't load the boiler history: {error}", { error: h.error }))}</div>`;
      const c = this._config;
      const { start: p0, end: p1, data } = h;
      const [t0, t1] = this._boilerView || [p0, p1];
      const pts = {};
      const sp = {};
      ["boiler", "flame", "hot_water", "flow_temp", "return_temp", "flow_setpoint", "modulation"].forEach((k) => {
        pts[k] = c[k] && data[c[k]] ? histPoints(data[c[k]]) : [];
        sp[k] = histSpans(pts[k], t0, t1);
      });
      const stats = boilerStats(sp, t0, t1);
      this._addPumps(stats, pts, data, t0, t1);
      const lanes = this._roomLanes(h.rooms || {}, t0, t1);
      const temps = [pts.flow_temp, pts.return_temp, pts.flow_setpoint];
      const vals = temps.flat().map(([, s]) => num(s)).filter((v) => v !== null && v > 0);
      const lo = vals.length ? Math.floor(Math.min(...vals) / 10) * 10 : 10;
      const hi = Math.max(vals.length ? Math.ceil(Math.max(...vals) / 10) * 10 : 60, lo + 20);
      const parts = [
        this._boilerZoomBar(t0, t1, p1),
        this._boilerFacts(stats, pts, lanes),
        this._chart(
          [
            ["set", pts.flow_setpoint],
            ["flow", pts.flow_temp],
            ["ret", pts.return_temp]
          ],
          t0,
          t1,
          lo,
          hi,
          "°",
          this._boilerBands(stats, t0, t1) + this._condLine(lo, hi, pts.return_temp.length),
          c.flow_temp || c.flame || c.boiler,
          false,
          this._stripClass()
        )
      ];
      if (pts.modulation.length)
        parts.push(this._chart([["mod", pts.modulation]], t0, t1, 0, 100, "%", "", c.modulation, true));
      parts.push(this._roomLanesHtml(lanes, t0, t1));
      parts.push(this._boilerTicks(t0, t1, p1));
      parts.push(this._boilerLegend(pts, lanes.length > 0));
      return parts.join("");
    },
    // Time axis: hours, or day and hour over more than a day; "now" at the end when it reaches now.
    _boilerTicks(t0, t1, p1) {
      const at = (t) => {
        const iso = new Date(t).toISOString();
        return t1 - t0 > 864e5 ? dayTime(iso) : hhmm(iso);
      };
      return `<div class="ticks"><span>${at(t0)}</span><span>${at(t0 + (t1 - t0) / 2)}</span><span>${esc(t1 >= p1 ? tr("now") : at(t1))}</span></div>`;
    },
    // Zoomed: the window shown, pan left and right, zoom out, back to the whole period. Else how to zoom.
    _boilerZoomBar(t0, t1, p1) {
      if (!this._boilerView)
        return `<div class="hint">${esc(tr("Drag across the chart to zoom in, or ctrl + scroll."))}</div>`;
      const at = (t) => p1 - t0 > 864e5 ? dayTime(new Date(t).toISOString()) : hhmm(new Date(t).toISOString());
      const names = [tr("Earlier"), tr("Later")];
      return zoomBarHtml(`${at(t0)} – ${t1 >= p1 ? tr("now") : at(t1)}`, names, tr("Whole period"));
    },
    // Zoom and pan over the fetched period; no new fetch, the numbers follow the window.
    _boilerZoom(z) {
      const h = this._boilerHist;
      this._setBoilerView(zoomStep(this._boilerView, [h.start, h.end], z));
    },
    _setBoilerView(win) {
      const h = this._boilerHist;
      this._boilerView = win && clampView(win[0], win[1], h.start, h.end);
      this._boilerKey = null;
      this._renderBoiler();
    },
    // On a chart: drag across to zoom to that stretch (a short tap opens the entity), ctrl + scroll zooms
    // around the pointer.
    _bindBoilerCharts(box) {
      const h = this._boilerHist;
      if (!h || !h.end) return;
      box.querySelectorAll(".bchart").forEach(
        (el) => bindDragZoom(el, {
          span: () => this._boilerView || [h.start, h.end],
          onZoom: (win) => this._setBoilerView(win),
          onTap: () => this._moreInfo(el.dataset.e)
        })
      );
    },
    // The numbers that say how the boiler runs: burner time and starts (short cycling), the time it
    // condenses, and the spread between flow and return.
    _boilerFacts(st, pts, lanes) {
      const flame = pts.flame.length > 0;
      const rooms = this._roomFacts(lanes);
      if (!flame && !pts.boiler.length)
        return `<div class="lsec"><div class="hint">${esc(tr("No burner history in the recorder."))}</div>${rooms}</div>`;
      return `<div class="lsec">${this._burnFact(st, flame)}${this._condFact(st)}${this._spreadFact(st)}${rooms}</div>`;
    },
    // Per room, over the period: its role as merged spans, from the room climate's role attribute.
    _roomLanes(data, t0, t1) {
      return this._rooms().map((r) => {
        const pts = histPoints(data[r.entity], (p) => p.a && p.a.role || "");
        return { entity: r.entity, label: r.label, roles: spansByValue(histSpans(pts, t0, t1)) };
      }).filter((l) => ROOM_LANES.some(([role]) => l.roles[role]));
    },
    // Who the boiler ran for: the time each room drove it, and the time rooms heated along.
    _roomFacts(lanes) {
      const list = (role) => lanes.map((l) => [l, spanMs(l.roles[role])]).filter(([, ms]) => ms >= 6e4).sort((x, y) => y[1] - x[1]).map(([l, ms]) => `${l.label} ${duration(ms)}`).join(", ");
      const drove = list("winner");
      const along2 = list("passenger");
      if (!drove && !along2) return "";
      const first = lanes[0].entity;
      return this._learnLine(
        first,
        "mdi:home-thermometer",
        drove ? tr("Drove the boiler: {rooms}", { rooms: drove }) : tr("No room drove the boiler"),
        along2 ? tr("Heated along: {rooms}", { rooms: along2 }) : ""
      );
    },
    // A lane per room under the chart: driving the boiler, calling for heat, heating along.
    _roomLanesHtml(lanes, t0, t1) {
      if (!lanes.length) return "";
      const pct = (t) => (t - t0) / (t1 - t0) * 100;
      const rows = lanes.map((l) => {
        const bars = ROOM_LANES.flatMap(
          ([role]) => (l.roles[role] || []).map(
            ([a, b]) => `<i class="${esc(role)}" data-s="${esc(role)}" style="left:${pct(a).toFixed(2)}%;width:${(pct(b) - pct(a)).toFixed(2)}%"></i>`
          )
        ).join("");
        return `<div class="rlane" role="button" data-e="${esc(l.entity)}">${bars}<span>${esc(l.label)}</span></div>`;
      });
      return `<div class="rlanes">${rows.join("")}</div>`;
    },
    _burnFact(st, flame) {
      const c = this._config;
      const avg = st.starts ? st.burnMs / st.starts / 6e4 : null;
      const sub = avg === null ? "" : tr("On average {n} min a burn", { n: fmt(avg, 0) });
      const short = st.starts >= SHORT_CYCLE_STARTS && avg !== null && avg < SHORT_BURN_MIN;
      return this._learnLine(
        flame ? c.flame : c.boiler,
        short ? "mdi:alert" : "mdi:fire",
        `${flame ? tr("Burner on") : tr("Central heating on")} ${duration(st.burnMs)} · ${trPlural(st.starts, "{n} start", "{n} starts")}`,
        short ? tr("{sub}: short cycling. A lower flow limit can help.", { sub }) : sub
      );
    },
    _condFact(st) {
      if (!st.retMs) return "";
      const share = Math.round(st.condMs / st.retMs * 100);
      return this._learnLine(
        this._config.return_temp,
        "mdi:water-thermometer",
        tr("Condensing {share} % of the heating time", { share }),
        share < 100 ? tr("Return below {temp}°: cooler water saves gas", { temp: CONDENSING_RETURN }) : tr("Return below {temp}°", { temp: CONDENSING_RETURN })
      );
    },
    _spreadFact(st) {
      if (!st.dtMs) return "";
      const dt = st.dtSum / st.dtMs;
      return this._learnLine(
        this._config.flow_temp,
        "mdi:thermometer-lines",
        tr("Flow {n}° above return while heating", { n: fmt(dt) }),
        dt < 5 ? tr("A small spread: the water flows fast or the radiators take little heat") : ""
      );
    },
    // Behind the lines: demand (central heating active) shaded, and along the bottom the flame,
    // amber while it fires for hot water.
    _boilerBands(st, t0, t1) {
      const pct = (t) => (t - t0) / (t1 - t0) * 100;
      const bars = (cls, spans) => spans.map(
        ([a, b]) => `<i class="${esc(cls)}" data-s="${esc(cls)}" style="left:${pct(a).toFixed(2)}%;width:${(pct(b) - pct(a)).toFixed(2)}%"></i>`
      );
      return [
        ...bars("dem", st.dem),
        ...bars("fire", st.burn),
        ...bars("dhw", st.dhw),
        ...bars("pump", st.pump || [])
      ].join("");
    },
    // The condensing limit as a dotted line, when it falls inside the scale.
    _condLine(lo, hi, hasReturn) {
      if (!hasReturn || CONDENSING_RETURN <= lo || CONDENSING_RETURN >= hi) return "";
      return `<b class="cond" data-s="cond" style="top:calc((100% - var(--strip, 0px)) * ${((hi - CONDENSING_RETURN) / (hi - lo)).toFixed(4)})"></b>`;
    },
    // The strip under the temperature lines for the flame and hot water bar, with a second row for the floor
    // pumps when a room has one. By the entities, not the period shown, so zooming keeps the chart's height.
    _stripClass() {
      return this._pumpEntities().length ? "bstrip two" : "bstrip";
    },
    _chart(series, t0, t1, lo, hi, unit, bands, entity, small = false, strip = "") {
      const H = 100;
      const paths = series.filter(([, p]) => p.length).map(
        ([cls, p]) => `<path class="${esc(cls)}" data-s="${esc(cls)}" d="${linePath(p, t0, t1, lo, hi, H, cls === "set")}"></path>`
      ).join("");
      const mid = Math.round((lo + hi) / 2);
      return `<div class="blane ${esc(strip)}"${small ? ` data-s="${esc(series[0][0])}"` : ""}><div class="baxis"><span>${esc(hi)}${esc(unit)}</span><span>${esc(mid)}${esc(unit)}</span><span>${esc(lo)}${esc(unit)}</span></div><div class="bchart${small ? " small" : ""}" role="button" data-e="${esc(entity || "")}">${bands}<svg viewBox="0 0 100 ${esc(H)}" preserveAspectRatio="none">${paths}</svg></div></div>`;
    },
    // The legend, each item a toggle: one tap hides or shows that line, band or room role.
    _boilerLegend(pts, rooms) {
      const rows = [
        ["flow", trMark("Flow"), "flow_temp"],
        ["ret", trMark("Return"), "return_temp"],
        ["set", trMark("Flow asked"), "flow_setpoint"],
        ["fire", trMark("Flame"), pts.flame.length ? "flame" : "boiler"],
        ["dhw", trMark("Hot water"), "hot_water"],
        ["dem", trMark("Demand"), "boiler"],
        ["pump", trMark("Floor pump"), "pump"],
        ["mod", trMark("Modulation"), "modulation"],
        ["cond", "", "return_temp"]
      ].filter(([, , k]) => pts[k].length).concat(rooms ? ROOM_LANES.map(([role, text]) => [role, text]) : []);
      const hide = this._boilerHide;
      const items = rows.map(
        ([k, text]) => `<button class="lg${hide.has(k) ? " off" : ""}" data-k="${esc(k)}" aria-pressed="${!hide.has(k)}"><i class="${esc(k)}"></i>${esc(k === "cond" ? tr("Condensing below {temp}°", { temp: CONDENSING_RETURN }) : tr(text))}</button>`
      );
      return `<div class="blegend">${items.join("")}</div>`;
    },
    _applyBoilerHide() {
      const box = this._el.boilv;
      BOILER_SERIES.forEach((k) => box.classList.toggle(`off-${k}`, this._boilerHide.has(k)));
      box.querySelectorAll(".lg").forEach((el) => {
        const off = this._boilerHide.has(el.dataset.k);
        el.classList.toggle("off", off);
        el.setAttribute("aria-pressed", String(!off));
      });
    }
  };

  // src/room-model.js
  var lacksReading = (st) => num(st.a.current_temperature) === null;
  function stoppedRole(st) {
    return pick(
      [
        { when: st.unavailable, role: trMark("Unavailable"), icon: "mdi:help-circle-outline" },
        // Shut down without any temperature (#529)
        { when: st.a.sensor_lost === "off", role: trMark("No reading"), icon: "mdi:thermometer-off" },
        {
          when: st.paused && st.reason === "window",
          role: trMark("Paused · window open"),
          icon: "mdi:window-open-variant"
        },
        // Away is the normal state of an empty house, not something to act on:
        // a calm "Away", the header says "nobody home" for the whole house.
        { when: st.paused && st.reason === "away", role: trMark("Away"), icon: "mdi:home-export-outline" },
        { when: st.paused, role: trMark("Paused"), icon: "mdi:pause" },
        // Off, but a missing temperature is still news (and the header counts it)
        { when: st.isOff && lacksReading(st), role: trMark("No reading"), icon: "mdi:thermometer-off" },
        { when: st.isOff, role: trMark("Off"), icon: "mdi:power" }
      ],
      null
    );
  }
  var noReading = (st) => lacksReading(st) && (st.own === "reached" || !st.own && !st.below);
  function heatingRole(st, ctx) {
    const winner = [
      { when: st.isWinner && ctx.heating, role: trMark("Heating"), icon: "mdi:fire" },
      { when: st.isWinner && ctx.pumping, role: trMark("Pumping"), icon: "mdi:pump" },
      { when: st.isWinner, role: trMark("Calls for heat"), icon: "mdi:fire" }
    ];
    const own = [
      { when: st.own === "waiting", role: trMark("Waits to heat along"), icon: "mdi:timer-sand" },
      { when: st.own === "calls_for_heat", role: trMark("Calls for heat"), icon: "mdi:thermometer-chevron-up" },
      // Without a temperature nobody knows whether it is warm enough; the integration then says reached
      { when: noReading(st), role: trMark("No reading"), icon: "mdi:thermometer-off" },
      { when: st.own === "reached", role: trMark("Reached"), icon: "mdi:check" },
      // The heat source runs for another room; the boiler entities only say
      // whether it fires or pumps (a switch heat source has neither: heating).
      { when: st.own === "passenger" && ctx.pumping, role: trMark("Pumping along"), icon: "mdi:pump" },
      { when: st.own === "passenger", role: trMark("Heating along"), icon: "mdi:radiator", along: true }
    ];
    return pick([...winner, ...own], null) || belowRole(st, ctx);
  }
  function belowRole(st, ctx) {
    return pick(
      [
        { when: st.below && ctx.heating, role: trMark("Heating along"), icon: "mdi:radiator", along: true },
        { when: st.below && ctx.pumping, role: trMark("Pumping along"), icon: "mdi:pump" },
        { when: st.below, role: trMark("Calls for heat"), icon: "mdi:thermometer-chevron-up" }
      ],
      { role: trMark("Reached"), icon: "mdi:check" }
    );
  }
  function rowRole(st, ctx) {
    const r = stoppedRole(st) || heatingRole(st, ctx);
    return { role: r.role, icon: r.icon, along: !!r.along };
  }
  function exerciseLine(d) {
    const adj = d.adjustments || [];
    const valves = adj.includes("valve_exercise");
    const floor = adj.includes("pump_run");
    if (valves && floor) return { text: tr("Weekly run · valves and floor heating"), icon: "mdi:valve", cls: "exercise" };
    if (valves) return { text: tr("Valve exercise · open a few minutes"), icon: "mdi:valve", cls: "exercise" };
    if (floor) return { text: tr("Floor heating weekly run · a few minutes"), icon: "mdi:heating-coil", cls: "exercise" };
    return null;
  }
  function decisionLine(a) {
    const d = a.decision;
    if (!d) return null;
    const exercise = exerciseLine(d);
    if (exercise) return exercise;
    if (d.reason === "sensor_lost")
      return {
        text: tr("No room sensor · holds {temp} on the valve", { temp: degrees(d.target) }),
        icon: "mdi:alert",
        cls: "lost"
      };
    if (d.reason === "no_temperature") return { text: tr("No temperature · shut down"), icon: "mdi:alert", cls: "lost" };
    if (d.reason === "bypass") return { text: tr("Bypass · always open"), icon: "mdi:valve-open", cls: "bypass" };
    if (d.reason === "away_eco")
      return {
        text: tr("Away · lowered to {temp}", { temp: degrees(d.target) }),
        icon: "mdi:home-export-outline",
        cls: "away"
      };
    if (d.reason === "frost_guard")
      return {
        text: tr("Frost guard · heats to {temp}", { temp: degrees(d.target) }),
        icon: "mdi:snowflake-thermometer",
        cls: "frost"
      };
    return null;
  }
  function sunLine(a, name) {
    const pending = a.sun_assist.status === "pending";
    const preset = name(a.preset_mode);
    const waits = a.sun_assist.check_at ? tr("Sun assist · {preset} waits, checks {time}", { preset, time: hhmm(a.sun_assist.check_at) }) : tr("Sun assist · {preset} waits", { preset });
    return {
      text: pending ? tr("Sun assist · reading the forecast") : waits,
      icon: "mdi:white-balance-sunny",
      cls: "sun"
    };
  }
  function currentPresetText(a, P, name) {
    const now = a.preset_mode && a.preset_mode !== "none" ? a.preset_mode : null;
    if (!now) return "";
    if (now !== "off" && P[now] && P[now].temperature === null)
      return tr("{preset} → Off (not used here)", { preset: name(now) });
    return name(now);
  }
  function presetLine(a, P, name) {
    const c = a.comfort;
    if (c && c.started)
      return {
        text: tr("{preset} by {time} · warming up since {since}", {
          preset: name(c.preset),
          time: hhmm(c.at),
          since: hhmm(c.starts)
        }),
        icon: "mdi:clock-check-outline",
        cls: "comfort"
      };
    let text = currentPresetText(a, P, name);
    const n = a.next_change;
    if (n) {
      const when = { preset: name(n.preset), time: hhmm(n.at) };
      let next = n.mode === "by" ? tr("{preset} by {time}", when) : tr("{preset} at {time}", when);
      if (c && c.at === n.at)
        next += ` · ${tr("starts {time}", { time: hhmm(c.starts) })}${c.learned ? "" : ` (${tr("not learned yet")})`}`;
      text = `${text ? `${text} · ` : ""}${next}`;
    }
    return { text: text || tr("Schedule"), icon: "mdi:clock-outline", cls: "" };
  }
  var waterKind = (b) => b.offline ? tr("Water") : b.dhw ? tr("Hot water") : tr("Cold water");
  function settlePending(r, a) {
    if (r.pending !== null && !r.timer && num(a.temperature) === r.pending) {
      r.pending = null;
      clearTimeout(r.clear);
    }
  }
  var isBelow = (a) => {
    const temp = num(a.temperature);
    const current = num(a.current_temperature);
    return temp !== null && current !== null && current < temp;
  };
  var tempRange = (a) => ({ min: a.min_temp ?? 5, max: a.max_temp ?? 30 });
  var builtinPreset = (id) => id === "eco" || id === "warm";
  function presetCell(st, r, p) {
    const pid = p.key || p.id;
    const v = st.temps[r.entity][pid];
    const unused = v === null || v === void 0;
    const sel = st.cell && st.cell[0] === r.entity && st.cell[1] === pid;
    return `<button class="cell${unused ? " nu" : ""}${sel ? " sel" : ""}" data-e="${esc(r.entity)}" data-p="${esc(pid)}" aria-label="${esc(r.label)} ${esc(p.name)}">${unused ? esc(tr("not used")) : `${fmt(v)}°`}</button>`;
  }
  function presetCellEditor(st) {
    const [e, pid] = st.cell;
    const p = st.presets.find((x) => (x.key || x.id) === pid);
    const v = st.temps[e][pid];
    const label = st.rooms.find((r) => r.entity === e).label;
    const off = v === null ? " disabled" : "";
    const value = v === null ? "<b>--</b>" : `<label class="cval"><input type="text" inputmode="decimal" enterkeyhint="done" value="${fmt(v)}" aria-label="${esc(tr("Temperature"))}"><span>°</span></label>`;
    return `<div class="cedit"><div><b style="font-size:13px;min-width:0;text-align:left">${esc(label)} · ${esc(p.name)}</b></div>
          ${builtinPreset(pid) ? "" : `<button class="btn nu" style="flex:none">${esc(v === null ? tr("Use here") : tr("Not used"))}</button>`}
          <button class="adj cdown" aria-label="${esc(tr("Lower"))}"${esc(off)}>−</button>${value}<button class="adj cup" aria-label="${esc(tr("Raise"))}"${esc(off)}>+</button></div>`;
  }
  function presetHeadEditor(p) {
    const fixed = builtinPreset(p.id);
    return `<div class="cedit" style="flex-direction:column;align-items:stretch"><div class="pform">
          <input type="text" class="pname" value="${esc(p.name)}" aria-label="${esc(tr("Preset name"))}">
          <input type="color" class="pcolor" value="${esc(p.color)}" aria-label="${esc(tr("Preset colour"))}">
          ${fixed ? "" : `<button class="btn premove" style="flex:none">${esc(tr("Remove"))}</button>`}</div>
          <div class="hint">${esc(fixed ? tr("Eco and Warm are built in: rename or recolour them, they can't be removed.") : tr("A preset still used in a schedule can't be removed."))}</div></div>`;
  }
  function newPresetIds(presets) {
    const taken = new Set(
      presets.filter((p) => !p.key).map((p) => p.id).concat(["off"])
    );
    const ids = {};
    presets.filter((p) => p.key).forEach((p) => {
      const base = p.name.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 28) || "preset";
      let id = base;
      for (let n = 2; taken.has(id); n++) id = `${base}_${n}`;
      taken.add(id);
      ids[p.key] = id;
    });
    return ids;
  }
  function blockTimesHtml(b, firstBlock, lastBlock, whole) {
    if (whole)
      return `<div class="hint">${esc(tr("One block for the whole day: split it to get a switch point you can move."))}</div>`;
    const from = firstBlock ? " disabled" : "";
    const to = lastBlock ? " disabled" : "";
    return `<div class="trow"><span class="hint">${esc(tr("From"))}</span><button class="adj" data-t="0" data-d="-1" aria-label="${esc(tr("Start 15 minutes earlier"))}"${esc(from)}>−</button><b>${hm(b[0])}</b><button class="adj" data-t="0" data-d="1" aria-label="${esc(tr("Start 15 minutes later"))}"${esc(from)}>+</button></div>
          <div class="trow"><span class="hint">${esc(tr("To"))}</span><button class="adj" data-t="1" data-d="-1" aria-label="${esc(tr("End 15 minutes earlier"))}"${esc(to)}>−</button><b>${hm(b[1])}</b><button class="adj" data-t="1" data-d="1" aria-label="${esc(tr("End 15 minutes later"))}"${esc(to)}>+</button></div>`;
  }
  function byHtml(b) {
    if (b[2] === "off") return "";
    return `<label class="opt bytoggle"><input type="checkbox" class="bychk"${b[3] ? " checked" : ""}><span><b>${esc(tr("Warm by {time}", { time: hm(b[0]) }))}</b><br><span class="hint">${esc(tr("Starts early, as late as the room's learned warm-up allows"))}</span></span></label>`;
  }
  function setBy(b, on) {
    if (on && b[2] !== "off") b[3] = true;
    else b.length = 3;
  }
  function wireBy(d, b, render) {
    const chk = d.querySelector(".bytoggle .bychk");
    if (chk)
      chk.addEventListener("change", () => {
        setBy(b, chk.checked);
        render();
      });
  }
  function nearestPoint(blocks, m0, reach) {
    let k = -1;
    let best = reach;
    blocks.forEach(([a], i) => {
      if (i > 0 && Math.abs(a - m0) <= best) {
        best = Math.abs(a - m0);
        k = i;
      }
    });
    return k;
  }
  function laneIndexAt(lanes, y, fallback) {
    let best = fallback;
    let dist = Infinity;
    lanes.forEach((l, i) => {
      const r = l.getBoundingClientRect();
      const dd = y < r.top ? r.top - y : y > r.top + r.height ? y - r.top - r.height : 0;
      if (dd < dist) {
        dist = dd;
        best = i;
      }
    });
    return best;
  }
  function capturePointer(el, ev) {
    if (!el.setPointerCapture || ev.pointerId === void 0) return;
    try {
      el.setPointerCapture(ev.pointerId);
    } catch {
    }
  }
  function laterTime(h) {
    const d = new Date(Date.now() + h * 36e5);
    return `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  }
  var hoursText = (h) => {
    const n = fmt(h, 1).replace(/\.0$/, "");
    return h === 1 ? tr("{n} hour", { n }) : tr("{n} hours", { n });
  };
  function manualBack(m, P, isOff, a) {
    if (!m) return isOff ? tr("off") : `${fmt(a.temperature)}°`;
    if (!m.restore.on) return tr("off");
    return m.restore.preset ? P[m.restore.preset]?.name ?? m.restore.preset : `${fmt(m.restore.target)}°`;
  }
  function listPointsHtml(blocks, options, P) {
    return blocks.map(
      ([a, , p, by], i) => `<div class="pt" data-i="${esc(i)}">
          <input type="time" step="900" aria-label="${esc(tr("Time"))}" value="${hm(a)}"${i === 0 ? " disabled" : ""}>
          <select aria-label="${esc(tr("Preset"))}">${options.map((k) => `<option value="${esc(k)}"${k === p ? " selected" : ""}>${esc(P[k].name)}${k !== "off" && P[k].temperature === null ? esc(` (${tr("not used: Off")})`) : ""}</option>`).join("")}</select>
          <label class="by" title="${esc(tr("Warm by this time: the room starts early"))}"><input type="checkbox" class="bychk"${by ? " checked" : ""}${p === "off" ? " disabled" : ""}>${esc(tr("by"))}</label>
          <button class="rm" aria-label="${esc(tr("Remove switch point"))}"${i === 0 ? " disabled" : ""}><ha-icon icon="mdi:close"></ha-icon></button></div>`
    ).join("");
  }
  var editable = (s) => !!s && s.attributes.schedule_state !== void 0 && s.attributes.schedule_state !== "blocked";
  var dayPct = (m) => `${Math.max(0, Math.min(1440, m)) / 1440 * 100}%`;

  // src/dialogs.js
  var DialogsMixin = {
    // ---------------------------------------------------------------- dialogs
    _openDialog(html, wire) {
      this._closeDialog();
      const d = document.createElement("div");
      d.className = "dlg";
      d.innerHTML = `<div class="dbox" role="dialog" aria-modal="true">${html}</div>`;
      d.addEventListener("click", (ev) => {
        if (ev.target === d) this._dismissDialog();
      });
      this.shadowRoot.appendChild(d);
      this._dlg = d;
      const close = d.querySelector(".dclose");
      if (close) close.addEventListener("click", () => this._dismissDialog());
      wire(d);
      const first = d.querySelector("input:checked, button.primary");
      if (first && first.focus) first.focus();
    },
    _closeDialog() {
      if (this._dlg) this._dlg.remove();
      this._dlg = null;
      this._dismiss = null;
    },
    // A tap beside the window, its ✕ or Escape. A window can set `_dismiss` to
    // do something else than close: ask first, or go back where it came from.
    _dismissDialog() {
      if (this._dismiss) this._dismiss();
      else this._closeDialog();
    },
    _head(title, sub) {
      return `<div class="dhead"><div><div class="dtitle">${esc(title)}</div><div class="dsub">${esc(sub || "")}</div></div>
      <button class="dclose" aria-label="${esc(tr("Close"))}"><ha-icon icon="mdi:close"></ha-icon></button></div>`;
    },
    _opt(name, value, title, small, checked) {
      return `<label class="opt"><input type="radio" name="${esc(name)}" value="${esc(value)}"${checked ? " checked" : ""}><span><b>${esc(title)}</b>${small ? `<small>${esc(small)}</small>` : ""}</span></label>`;
    },
    // "Keep this until" (set_override): on a room with a schedule until a
    // schedule change, with scheduling off for the room's own time.
    // Type a value or hold − or +; above the room temperature turns an off room on.
    _targetTap(entityId) {
      const s = this._state(entityId);
      const r = this._rows.get(entityId);
      if (!s || !r || BAD.includes(s.state)) return;
      const a = s.attributes;
      const scheduled = ["active", "suspended"].includes(a.schedule_state);
      const mine = ["off", void 0].includes(a.schedule_state);
      if (!scheduled && !mine) return;
      const isOff = s.state === "off";
      const t = {
        entityId,
        r,
        a,
        isOff,
        step: this._step(r.room, a),
        value: num(this._rowTarget(r, a, isOff)) ?? 20,
        ...tempRange(a)
      };
      const html = scheduled ? this._keepUntilHtml(r, a) : this._keepForHtml(r, a, isOff);
      this._openDialog(html, (d) => this._wireTarget(d, t));
    },
    // A scheduled room: keep the value until the next change, for hours, or until changed.
    _keepUntilHtml(r, a) {
      const P = presetMap(a);
      const nc = a.next_change;
      const past = (h) => nc && new Date(nc.at) < new Date(Date.now() + h * 36e5) ? `, ${tr("past the {time} change", { time: hhmm(nc.at) })}` : "";
      const o = a.override;
      const says = nc ? tr("Schedule says {preset} until {time}", {
        preset: P[a.preset_mode] ? P[a.preset_mode].name : "",
        time: hhmm(nc.at)
      }) : tr("Follows its schedule");
      const next = nc ? tr("{preset} at {time}", { preset: P[nc.preset] ? P[nc.preset].name : nc.preset, time: hhmm(nc.at) }) : "";
      const until = (h) => tr("until {time}", { time: laterTime(h) }) + past(h);
      return `${this._head(r.room.label, says)}${this._dset(a)}
        <fieldset><legend>${esc(tr("Keep this until"))}</legend>
          ${this._opt("until", "next_change", tr("Next schedule change"), next, !o || !!o.until)}
          ${this._opt("until", "1", tr("{n} hour", { n: 1 }), until(1), false)}
          ${this._opt("until", "3", tr("{n} hours", { n: 3 }), until(3), false)}
          ${this._opt("until", "permanent", tr("Until I change it"), tr("schedule off for this room until Back to schedule"), !!o && !o.until)}
        </fieldset>
        <label class="opt"><input type="checkbox" class="keep"${o && o.keep_when_away ? " checked" : ""}><span><b>${esc(tr("Keep when everyone is away"))}</b>
          <small>${esc(tr("Off: this change ends when the house goes away. On: for a visitor Home Assistant doesn't track."))}</small></span></label>
        <div class="dbtns"><button class="btn back">${esc(tr("Back to schedule"))}</button><button class="btn primary set"></button></div>`;
    },
    // Scheduling off: the change ends after the room's own time, then the room goes back
    _keepForHtml(r, a, isOff) {
      const m = a.manual;
      const own = num(a.manual_change_hours) ?? 3;
      const back = manualBack(m, presetMap(a), isOff, a);
      const sub = m && m.until ? tr("Changed by hand until {time}, then {back}", { time: this._when(m.until), back }) : !isOff && a.drives_heat_source === false ? tr("Warms up when another room heats the boiler") : tr("Scheduling off · you control it");
      const until = (h) => tr("until {time}", { time: laterTime(h) });
      const choices = own > 0 ? [["next_change", hoursText(own), `${tr("the room setting")} · ${until(own)}`]] : [];
      [1, 3].filter((h) => h !== own).forEach((h) => choices.push([String(h), hoursText(h), until(h)]));
      const untilChanged = !!m && !m.until;
      return `${this._head(r.room.label, sub)}${this._dset(a)}
        <fieldset><legend>${esc(tr("Keep this for"))}</legend>
          ${choices.map(([v, t, small], i) => this._opt("until", v, t, small, i === 0 && !untilChanged)).join("")}
          ${this._opt("until", "permanent", tr("Until I change it"), tr("no end: the room keeps this"), own <= 0 || untilChanged)}
        </fieldset>
        <div class="hint">${esc(tr("Then the room goes back to {back}. Above the room temperature turns the room on.", { back }))}</div>
        <div class="dbtns">${m ? `<button class="btn back">${esc(tr("Back now"))}</button>` : ""}<button class="btn primary set"></button></div>`;
    },
    _wireTarget(d, t) {
      const input = d.querySelector(".dv input");
      const clamp = (v) => Math.round(Math.min(t.max, Math.max(t.min, Math.round(v / t.step) * t.step)) * 100) / 100;
      const show = () => {
        if (document.activeElement !== input) input.value = fmt(t.value);
        d.querySelector(".set").textContent = t.isOff && t.value > num(t.a.current_temperature) ? tr("Heat to {temp}°", { temp: fmt(t.value) }) : tr("Set {temp}°", { temp: fmt(t.value) });
      };
      const move = (dir) => {
        t.value = clamp(t.value + dir * t.step);
        show();
      };
      holdRepeat(d.querySelector(".ddown"), () => move(-1));
      holdRepeat(d.querySelector(".dup"), () => move(1));
      input.addEventListener("focus", () => input.select());
      input.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter") input.blur();
      });
      input.addEventListener("change", () => {
        const v = typedTemp(input.value);
        if (v !== null) t.value = clamp(v);
        input.value = fmt(t.value);
        show();
      });
      const back = d.querySelector(".back");
      if (back)
        back.addEventListener("click", () => {
          this._call(INTEGRATION, "resume_schedule", { entity_id: t.entityId });
          this._closeDialog();
        });
      d.querySelector(".set").addEventListener("click", () => {
        const typed = typedTemp(input.value);
        if (typed !== null) t.value = clamp(typed);
        this._setOverride(d, t);
      });
      show();
    },
    _setOverride(d, t) {
      const until = d.querySelector('input[name="until"]:checked').value;
      const data = { entity_id: t.entityId, temperature: t.value };
      const keep = d.querySelector(".keep");
      if (keep) data.keep_when_away = keep.checked;
      if (/^\d+(\.\d+)?$/.test(until)) data.duration = { hours: Number(until) };
      else data.until = until;
      t.r.pending = null;
      this._call(INTEGRATION, "set_override", data);
      this._closeDialog();
    },
    // The value of the target dialog: − or + (hold repeats) around a value you can type
    _dset(a) {
      return `<div class="dset"><button class="adj ddown" aria-label="${esc(tr("Lower target"))}"><ha-icon icon="mdi:minus"></ha-icon></button>
      <div class="dval"><label class="dv"><input type="text" inputmode="decimal" enterkeyhint="done" aria-label="${esc(tr("Target temperature"))}"><span>°</span></label><small>${esc(tr("now {temp}°", { temp: fmt(a.current_temperature) }))}</small></div>
      <button class="adj dup" aria-label="${esc(tr("Raise target"))}"><ha-icon icon="mdi:plus"></ha-icon></button></div>`;
    },
    // Every room without a schedule, also the ones this card doesn't list
    // (a card with `thermostats`), each with Make schedule and Scheduling off.
    _noSchedDialog() {
      const rooms = this._houseRooms(this._rooms()).filter((r) => {
        const t = this._state(r.entity);
        return t && t.attributes.schedule_state === "none";
      });
      if (!rooms.length) return this._closeDialog();
      const html = `${this._head(tr("Rooms without a schedule"), tr("Each holds the Temperature without schedule until you choose"))}
      <div class="lanes">${rooms.map(
        (r) => `<div class="dbtns" style="align-items:center"><span style="flex:1;font-weight:500">${esc(r.label)}</span>
        <button class="btn primary make" data-e="${esc(r.entity)}" style="flex:none">${esc(tr("Make schedule"))}</button><button class="btn mine" data-e="${esc(r.entity)}" style="flex:none">${esc(tr("Scheduling off"))}</button></div>`
      ).join("")}</div>
      <div class="hint">${esc(tr("Make schedule starts with Eco, Warm 07:00 to 22:00, Eco, every day. Scheduling off: the room is yours, with presets and targets set by hand."))}</div>`;
      this._openDialog(html, (d) => {
        d.querySelectorAll(".make").forEach(
          (b) => b.addEventListener("click", () => this._makeDialog(b.dataset.e, () => this._noSchedDialog()))
        );
        d.querySelectorAll(".mine").forEach(
          (b) => b.addEventListener("click", async () => {
            await this._call(INTEGRATION, "set_schedule", { entity_id: b.dataset.e, scheduling: "off" });
            setTimeout(() => this._noSchedDialog(), 300);
          })
        );
      });
    },
    _roomLabel(entityId) {
      const r = this._houseRooms(this._rooms()).find((x) => x.entity === entityId);
      const s = this._state(entityId);
      return r ? r.label : s && s.attributes.friendly_name || entityId;
    },
    // Make schedule: the default week, every day; save is enough.
    _makeDialog(entityId, after = null) {
      const s = this._state(entityId);
      if (!s) return;
      const r = { room: { label: this._roomLabel(entityId) } };
      const P = presetMap(s.attributes);
      const blocks = weekBlocks(defaultWeek())[0];
      const t = (p) => P[p] && P[p].temperature !== null ? ` ${fmt(P[p].temperature)}°` : "";
      const html = `${this._head(r.room.label, tr("Start with this day, every day; change it in the Week view later."))}
      <div><div class="bar" style="height:22px;cursor:default">${this._bars(blocks, P)}</div>
        <div class="ticks" style="margin-left:0"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div></div>
      <div class="hint">${esc(
        tr("{eco} until 07:00, {warm} until 22:00, then {eco2} again.", {
          eco: `${P.eco ? P.eco.name : "Eco"}${t("eco")}`,
          warm: `${P.warm ? P.warm.name : "Warm"}${t("warm")}`,
          eco2: P.eco ? P.eco.name : "Eco"
        })
      )}</div>
      <div class="dbtns"><button class="btn cancel">${esc(tr("Cancel"))}</button><button class="btn primary save">${esc(tr("Save schedule"))}</button></div>`;
      this._openDialog(html, (d) => {
        d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
        d.querySelector(".save").addEventListener("click", async () => {
          const ok = await this._call(INTEGRATION, "set_schedule", { entity_id: entityId, week: defaultWeek() });
          if (after && ok) setTimeout(after, 300);
          else this._closeDialog();
        });
      });
    },
    // Guest mode: someone is home, until switched off or a set time.
    _guestDialog() {
      const id = this._guest;
      const gs = this._state(id);
      if (!gs) return;
      const on = gs.state === "on";
      const end = new Date(Date.now() + 24 * 36e5);
      const local = `${end.getFullYear()}-${pad(end.getMonth() + 1)}-${pad(end.getDate())}T${pad(end.getHours())}:00`;
      const html = `${this._head(tr("Someone is home"), tr("For visitors Home Assistant doesn't track. Presence is ignored and every room follows its schedule, as if you were home."))}
      <fieldset><legend>${esc(tr("Ends"))}</legend>
        ${this._opt("ends", "off", tr("Until I turn it off"), tr("stays on when you come home and leave again"), true)}
        <label class="opt"><input type="radio" name="ends" value="at"><span><b>${esc(tr("At a set time"))}</b><input type="datetime-local" class="at" value="${esc(local)}"></span></label>
      </fieldset>
      <div class="dbtns">${on ? `<button class="btn stop">${esc(tr("Turn off"))}</button>` : ""}<button class="btn primary start">${esc(on ? tr("Save") : tr("Start guest mode"))}</button></div>`;
      this._openDialog(html, (d) => {
        const stop = d.querySelector(".stop");
        if (stop)
          stop.addEventListener("click", () => {
            this._call(INTEGRATION, "set_guest_mode", { on: false });
            this._closeDialog();
          });
        d.querySelector(".at").addEventListener("focus", () => {
          d.querySelector('input[value="at"]').checked = true;
        });
        d.querySelector(".start").addEventListener("click", () => {
          const data = { on: true };
          if (d.querySelector('input[name="ends"]:checked').value === "at")
            data.until = new Date(d.querySelector(".at").value).toISOString();
          this._call(INTEGRATION, "set_guest_mode", data);
          this._closeDialog();
        });
      });
    },
    _step(room, a) {
      return Number(room.step || this._config.step || a.target_temp_step || 0.5);
    },
    // Where an off room starts: with scheduling off its room temperature
    // on the step (the integration turns a room on there), with a schedule what
    // the schedule says.
    _offTarget(room, a) {
      const cur = num(a.current_temperature);
      if (!["off", void 0].includes(a.schedule_state) || cur === null) return a.temperature;
      const step = this._step(room, a);
      const v = Math.round(cur / step) * step;
      return Math.round(Math.min(a.max_temp ?? 30, Math.max(a.min_temp ?? 5, v)) * 100) / 100;
    },
    _adjust(entityId, dir) {
      const r = this._rows.get(entityId);
      const s = this._state(entityId);
      if (!r || !s) return;
      const a = s.attributes;
      const step = this._step(r.room, a);
      const min = a.min_temp ?? 5;
      const max = a.max_temp ?? 30;
      const start = s.state === "off" ? this._offTarget(r.room, a) : a.temperature;
      const base = Number(r.pending !== null ? r.pending : start ?? min);
      let v = Math.round((base + dir * step) / step) * step;
      v = Math.round(Math.min(max, Math.max(min, v)) * 100) / 100;
      r.pending = v;
      clearTimeout(r.timer);
      clearTimeout(r.clear);
      r.timer = setTimeout(() => {
        r.timer = null;
        this._hass.callService("climate", "set_temperature", { entity_id: entityId, temperature: v });
        r.clear = setTimeout(() => {
          r.pending = null;
          this._update();
        }, 5e3);
        this._update();
      }, 800);
      this._update();
    },
    _modeTap(entityId) {
      const r = this._rows.get(entityId);
      const s = this._state(entityId);
      if (!s) return;
      const modes = s.attributes.hvac_modes || [];
      const onMode = r && r.room.on_mode || this._config.on_mode || (modes.includes("heat") ? "heat" : modes.find((m) => m !== "off"));
      this._hass.callService("climate", "set_hvac_mode", {
        entity_id: entityId,
        hvac_mode: s.state === "off" ? onMode : "off"
      });
    },
    _moreInfo(entityId) {
      if (!entityId) return;
      const ev = new Event("hass-more-info", { bubbles: true, composed: true });
      ev.detail = { entityId };
      this.dispatchEvent(ev);
    }
  };

  // src/learning-model.js
  var OUTDOOR_BANDS = [
    ["below_0", -Infinity, 0],
    ["0_8", 0, 8],
    ["8_15", 8, 15],
    ["above_15", 15, Infinity]
  ];
  var BAND_LABELS = {
    below_0: trMark("below 0°"),
    "0_8": trMark("0–8°"),
    "8_15": trMark("8–15°"),
    above_15: trMark("above 15°")
  };
  var STEADY_BAND = 0.1;
  var NIGHT_TARGET = 0.3;
  var NIGHTS_PROVEN = 30;
  var OUTDOOR_MIN_ZOOM = 2;
  var INDEX_MIN_ZOOM = 5;
  var MODEL_DAYS = 60;
  var NIGHT_DAYS = 120;
  var median = (list) => {
    const s = [...list].sort((a, b) => a - b);
    const m = s.length >> 1;
    return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
  };
  function outdoorScale(values) {
    const v = values.filter((x) => x !== null);
    const lo = Math.min(-5, ...v.map((x) => Math.floor(x / 5) * 5));
    const hi = Math.max(15, ...v.map((x) => Math.ceil(x / 5) * 5));
    return [lo, hi];
  }
  function niceMax(values, step, min) {
    return Math.max(min, Math.ceil(Math.max(0, ...values) / step) * step);
  }
  function warmUpPoints(records) {
    return records.filter((r) => !isTopUp(r) && num(r.rise_min) !== null && num(r.outdoor_avg) !== null).map((r) => ({ r, x: Number(r.outdoor_avg), y: Number(r.rise_min), used: !!r.valid }));
  }
  function modelLines(heatUp) {
    const by = {};
    heatUp.forEach((rec) => {
      const m = num(rec.prediction && rec.prediction.reach_min);
      if (m !== null && rec.band) (by[rec.band] = by[rec.band] || []).push(m);
    });
    return OUTDOOR_BANDS.filter(([k]) => by[k]).map(([k, from, to]) => ({ band: k, from, to, y: median(by[k]) }));
  }
  var SCHEMA_FLOW = 4;
  function outputScale(r) {
    const schema = num(r.schema) ?? 1;
    const cap = num(r.max_ch);
    if (schema === SCHEMA_FLOW) return 1;
    return schema >= 3 && cap !== null && cap > 0 ? cap : 100;
  }
  function effectiveGain(r, key) {
    const v = num(r.params && r.params[key]);
    return v === null ? null : Math.round(v * outputScale(r) * 1e6) / 1e6;
  }
  function overshootBars(records) {
    const bars = records.filter((r) => r.valid && !isTopUp(r) && !r.shadow && num(r.overshoot) !== null).sort((a, b) => String(a.start).localeCompare(String(b.start)));
    const changes = [];
    bars.forEach((r, i) => {
      const p = bars[i - 1];
      if (!p) return;
      for (const [key, name] of [
        ["ki", "Ki"],
        ["kp", "Kp"]
      ]) {
        const a = effectiveGain(p, key);
        const b = effectiveGain(r, key);
        if (a !== null && b !== null && a !== b) {
          changes.push({ at: i, name, from: num(p.params[key]), to: num(r.params[key]) });
          return;
        }
      }
    });
    return { bars, changes };
  }
  function sinceChange(bars, changes) {
    if (!changes.length) return null;
    const at = changes[changes.length - 1].at;
    const avg = (list) => list.length ? list.reduce((s, r) => s + Number(r.overshoot), 0) / list.length : null;
    const after = bars.slice(at);
    const before = bars.slice(0, at);
    return { n: after.length, avg: avg(after), before: avg(before) };
  }
  function nightErrors(nights) {
    return nights.filter((n) => n.valid && num(n.prediction_error) !== null).sort((a, b) => String(a.start).localeCompare(String(b.start))).slice(-NIGHTS_PROVEN);
  }
  function nightStats(nights) {
    if (!nights.length) return null;
    const abs = nights.map((n) => Math.abs(Number(n.prediction_error)));
    return { avg: abs.reduce((s, v) => s + v, 0) / abs.length, worst: Math.max(...abs) };
  }
  function curvePoints(curve, warmUps) {
    const outdoor = {};
    warmUps.forEach((r) => {
      if (num(r.outdoor_avg) !== null) outdoor[r.start] = Number(r.outdoor_avg);
    });
    const pts = curve.filter((r) => num(r.hold_flow) !== null && outdoor[r.start] !== void 0).map((r) => ({ r, x: outdoor[r.start], y: Number(r.hold_flow) }));
    return { pts, line: fitLine(pts) };
  }
  function fitLine(pts) {
    const n = pts.length;
    if (n < 3) return null;
    const mx = pts.reduce((s, p) => s + p.x, 0) / n;
    const my = pts.reduce((s, p) => s + p.y, 0) / n;
    const sxx = pts.reduce((s, p) => s + (p.x - mx) ** 2, 0);
    if (sxx < 1) return null;
    const slope = pts.reduce((s, p) => s + (p.x - mx) * (p.y - my), 0) / sxx;
    return { slope, at: (x) => my + slope * (x - mx) };
  }
  function progressOf(text, pattern) {
    const m = String(text || "").match(pattern);
    return m ? [Number(m[1]), Number(m[2])] : null;
  }
  function barState(f, pattern) {
    const n = progressOf(f.text, pattern);
    const done = n ? Math.min(100, n[1] ? n[0] / n[1] * 100 : 0) : f.proven ? 100 : 0;
    return { n, done, stalled: !f.proven && !!n && n[1] > 0 && n[0] >= n[1] };
  }
  var PROGRESS_PATTERNS = {
    gas: /(\d+) of (\d+) days/,
    night: /(\d+) of (\d+) predicted nights/,
    pid: /(\d+) of (\d+) outdoor bands/
  };
  function holdTable(rooms, blocks) {
    return (Array.isArray(rooms) ? rooms : []).map((r) => ({
      room: String(r.room || ""),
      topUps: num(r.top_ups) ?? 0,
      rows: blocks.filter(([k]) => r.blocks && r.blocks[k]).map(([k, label]) => {
        const b = r.blocks[k];
        const errs = (b.errors || []).map((e) => Math.abs(Number(e))).filter((e) => !isNaN(e));
        return {
          label,
          coast: num(b.median),
          n: num(b.coasts) ?? 0,
          within: errs.length ? errs.reduce((s, e) => s + e, 0) / errs.length : null
        };
      })
    })).filter((r) => r.rows.length);
  }

  // src/learning.js
  var LearningMixin = {
    _learningEntities() {
      const ents = this._hass.entities || {};
      const out = {};
      Object.keys(ents).forEach((k) => {
        const key = ents[k].platform === INTEGRATION && LEARN_KEYS[ents[k].translation_key];
        if (key && k.startsWith(key === "events" ? "event." : "sensor.")) out[key] = k;
      });
      return out;
    },
    // The heating system's config entry, from the device of one of its entities (null: ask for the only one).
    _entryOf(entityId) {
      const ent = (this._hass.entities || {})[entityId];
      const dev = ent && ent.device_id && this._hass.devices && this._hass.devices[ent.device_id];
      const entries = dev && dev.config_entries || [];
      return entries.length === 1 ? entries[0] : null;
    },
    // The records behind the graphs, through get_learning_history: the warm-ups of the last days (without
    // them there is nothing to show), and the heat-up model, nights and heating curve over longer. Fetched
    // again after every learning event and every change of the warm-up sensor, so a finished warm-up shows up.
    async _fetchHistory(L) {
      const entry = this._entryOf(L.progress);
      const ask = async (kind, days) => {
        const data = { kind, days };
        if (entry) data.config_entry_id = entry;
        const res = await this._hass.callWS({
          type: "call_service",
          domain: INTEGRATION,
          service: "get_learning_history",
          service_data: data,
          return_response: true
        });
        return res && res.response && res.response.records || [];
      };
      const soft = (kind, days) => ask(kind, days).catch(() => []);
      try {
        const [records, heatUp, nights, curve] = await Promise.all([
          ask("warm_ups", Math.max(HISTORY_DAYS, MODEL_DAYS)),
          soft("heat_up", MODEL_DAYS),
          soft("nights", NIGHT_DAYS),
          soft("heating_curve", MODEL_DAYS)
        ]);
        this._history = { records, heatUp, nights, curve };
      } catch (err) {
        this._history = { error: err && err.message || String(err) };
      }
      this._learnKey = null;
      if (this._view === "learning") this._renderLearning(this._learningEntities());
    },
    _renderLearning(L) {
      const S = (k) => this._state(L[k]);
      const histKey = JSON.stringify([S("events") && S("events").state, S("warm_up") && S("warm_up").state]);
      if (histKey !== this._histKey) {
        this._histKey = histKey;
        this._fetchHistory(L);
      }
      const key = JSON.stringify([
        Object.keys(LEARN_KEYS).map((t) => {
          const s = S(LEARN_KEYS[t]);
          return s ? [s.state, s.attributes] : null;
        }),
        this._history
      ]);
      if (key === this._learnKey) return;
      this._learnKey = key;
      const box = this._el.learnv;
      this._learnDetail = {};
      this._learnRanges = {};
      this._learnZoom = this._learnZoom || {};
      box.innerHTML = `
      <div class="lsec"><h4>${esc(tr("Now"))}</h4>${this._learnNow(L)}</div>
      <div class="lsec"><h4>${esc(tr("Progress to proven"))}</h4>${this._learnProgress(L)}</div>
      ${this._learnGraphsHtml()}
      ${this._learnModels(L)}`;
      box.querySelectorAll("[data-e]").forEach((el) => el.addEventListener("click", () => this._moreInfo(el.dataset.e)));
      this._bindLearnZoom(box);
      box.querySelectorAll("[data-g]").forEach(
        (el) => el.addEventListener("click", () => {
          const out = box.querySelector(`.ldetail[data-g="${el.dataset.g}"]`);
          if (out) out.textContent = this._learnDetail[el.dataset.g][Number(el.dataset.i)] || "";
        })
      );
    },
    _learnLine(entityId, icon, main, sub) {
      return `<div class="litem" role="button" data-e="${esc(entityId)}"><ha-icon icon="${esc(icon)}"></ha-icon><span>${esc(main)}${sub ? `<small>${esc(sub)}</small>` : ""}</span></div>`;
    },
    _learnNow(L) {
      const lines = [];
      const wu = this._state(L.warm_up);
      if (wu) {
        const a = wu.attributes;
        let text = tr("No warm-up right now");
        if (wu.state === "warming_up")
          text = tr("{room} warming up from {from}° to {to}° since {time}", {
            room: a.room,
            from: fmt(a.start_temperature),
            to: fmt(a.target),
            time: hhmm(a.start)
          });
        else if (wu.state === "watching") text = tr("{room} on target, watching the overshoot", { room: a.room });
        lines.push(this._learnLine(L.warm_up, "mdi:radiator", text));
      }
      const adv = this._state(L.advice);
      if (adv) {
        const check = adv.attributes.check;
        lines.push(
          this._learnLine(
            L.advice,
            "mdi:tune-variant",
            tr("PID advice: {advice}", { advice: adv.state }),
            check ? String(check) : ""
          )
        );
      }
      const night = this._state(L.night);
      if (night) {
        const err = num(night.attributes.last_error);
        const sub = err === null ? "" : err >= 0 ? tr("Last night ended {n}° above the prediction", { n: fmt(Math.abs(err)) }) : tr("Last night ended {n}° below the prediction", { n: fmt(Math.abs(err)) });
        const main = /^\d\d:\d\d$/.test(night.state) ? tr("Night model: start the morning warm-up at {time}", { time: night.state }) : tr("Night model: {state}", { state: night.state });
        lines.push(this._learnLine(L.night, "mdi:weather-night", main, sub));
      }
      return lines.join("");
    },
    // Progress to proven: a bar per feature, the count from its text; tap for the text itself.
    _learnProgress(L) {
      const pr = this._state(L.progress);
      const a = pr ? pr.attributes : {};
      return LEARN_FEATURES.filter(([k]) => a[k]).map(([k, name]) => this._learnBar(L, k, name, a[k])).join("");
    },
    _learnBar(L, k, name, f) {
      const { n, done, stalled } = barState(f, PROGRESS_PATTERNS[k]);
      const value = f.proven ? tr("proven") : n ? `${n[0]}/${n[1]}` : tr("learning");
      const reason = k === "night" ? tr("Enough nights, not accurate enough yet") : tr("Enough data, not proven yet");
      const note = stalled ? `<em class="lnote">${esc(reason)}</em>` : "";
      return `<div class="lbar${f.proven ? " proven" : ""}${stalled ? " stalled" : ""}" role="button" data-e="${esc(L.progress)}" title="${esc(f.text || "")}"><span>${esc(tr(name))}</span><i class="trk"><b style="width:${done.toFixed(1)}%"></b></i><small>${esc(value)}</small>${note}</div>`;
    },
    // The graphs: each with a heading, the chart and a one-line caption.
    _learnGraphsHtml() {
      const h = this._history;
      if (!h) return `<div class="hint">${esc(tr("Loading…"))}</div>`;
      if (h.error) return `<div class="hint">${esc(tr("Couldn't load the warm-ups: {error}", { error: h.error }))}</div>`;
      if (!h.records.length) {
        this._learnZoom = {};
        return `<div class="hint">${esc(tr("No warm-ups recorded yet."))}</div>`;
      }
      return [
        `<div class="hint">${esc(tr("Drag across the chart to zoom in, or ctrl + scroll."))}</div>`,
        this._warmUpGraphHtml(h),
        this._overshootGraphHtml(h),
        this._nightGraphHtml(h),
        this._curveGraphHtml(h)
      ].join("");
    },
    _lsecHtml(title, right, body, caption, g) {
      return `<div class="lsec"><h4 class="lh"><span>${esc(title)}</span><em>${esc(right)}</em></h4>${body}<div class="dsub">${esc(caption)}</div>${g ? `<div class="dsub ldetail" data-g="${esc(g)}" aria-live="polite"></div>` : ""}</div>`;
    },
    // A plot: y axis left, the area with its parts, x ticks under it.
    // `rest`: percent of the width left empty at the right, so the last tick stands under the last dot.
    _lplotHtml(yLabels, area, ticks, rest = 0, g = "") {
      const axis = yLabels.map((t) => `<span>${esc(t)}</span>`).join("");
      const last = ticks.length - 1;
      const spans = ticks.map(
        (t, i) => `<span${i === last && i > 0 && rest ? ` style="margin-right:${rest.toFixed(2)}%"` : ""}>${esc(t)}</span>`
      ).join("");
      return `<div class="blane"><div class="baxis">${axis}</div><div class="bchart lplot" data-zg="${esc(g)}">${area}</div></div><div class="ticks">${spans}</div>`;
    },
    // The window of graph `g` inside its whole range `full`, at least `min` wide (`whole`: whole numbers).
    // Remembers the range for the zoom bar, drag and buttons.
    _learnWin(g, full, min, whole) {
      const z = this._learnZoom[g];
      const win = z && clampRange(z[0], z[1], full[0], full[1], min) || null;
      this._learnRanges[g] = { full, min, whole, win };
      if (!win) delete this._learnZoom[g];
      return win || full;
    },
    // Zoomed: the window as text with pan, zoom out and reset buttons. `names`: the two pan buttons.
    _learnZoomBar(g, text, names) {
      const r = this._learnRanges[g];
      return r.win ? `<div data-zb="${esc(g)}">${zoomBarHtml(text, names, tr("Whole range"))}</div>` : "";
    },
    _setLearnZoom(g, win) {
      const r = this._learnRanges[g];
      if (win && r.whole) win = [Math.floor(win[0]), Math.ceil(win[1])];
      const z = win && clampRange(win[0], win[1], r.full[0], r.full[1], r.min);
      if (z) this._learnZoom[g] = z;
      else delete this._learnZoom[g];
      this._learnKey = null;
      this._renderLearning(this._learningEntities());
    },
    // Drag across a graph to zoom to that stretch, ctrl + scroll around the pointer, the bar's buttons.
    // A tap on a dot or bar still shows its details: the drag only takes over from 8 px.
    _bindLearnZoom(box) {
      box.querySelectorAll(".lplot[data-zg]").forEach((el) => {
        const g = el.dataset.zg;
        const r = this._learnRanges[g];
        if (!r) return;
        bindDragZoom(el, { span: () => r.win || r.full, onZoom: (win) => this._setLearnZoom(g, win) });
      });
      box.querySelectorAll("[data-zb] [data-z]").forEach(
        (el) => el.addEventListener("click", () => {
          const g = el.closest("[data-zb]").dataset.zb;
          const r = this._learnRanges[g];
          this._setLearnZoom(g, zoomStep(r.win, r.full, el.dataset.z));
        })
      );
    },
    // Tick labels along an outdoor temperature axis: every 5° for the whole range, else five along the window.
    _outdoorTicks(x0, x1, zoomed) {
      const ticks = [];
      if (!zoomed) {
        for (let x = x0; x <= x1; x += 5) ticks.push(String(x));
        return ticks;
      }
      for (let i = 0; i < 5; i++) ticks.push(fmt(x0 + (x1 - x0) * i / 4, x1 - x0 < 8 ? 1 : 0));
      return ticks;
    },
    _shortDate(iso) {
      const d = new Date(iso);
      return isNaN(d.getTime()) ? "" : d.toLocaleDateString(dateLocale(), { day: "numeric", month: "short" });
    },
    _warmUpGraphHtml(h) {
      const pts = warmUpPoints(h.records.filter((r) => Date.now() - new Date(r.start).getTime() < HISTORY_DAYS * 864e5));
      if (!pts.length)
        return `<div class="lsec"><h4>${esc(tr("Minutes to target vs outdoor °C"))}</h4><div class="hint">${esc(tr("No warm-ups with an outdoor temperature yet."))}</div></div>`;
      const full = outdoorScale(pts.map((p) => p.x));
      const [x0, x1] = this._learnWin("warm", full, OUTDOOR_MIN_ZOOM);
      const zoomed = x0 !== full[0] || x1 !== full[1];
      const y1 = niceMax(
        pts.map((p) => p.y),
        30,
        60
      );
      const px2 = (x) => (Math.min(x1, Math.max(x0, x)) - x0) / (x1 - x0) * 100;
      const py = (y) => (y1 - y) / y1 * 100;
      const rooms = [...new Set(pts.map((p) => p.r.area || ""))].sort();
      const color = (area2) => PALETTE[rooms.indexOf(area2) % PALETTE.length];
      const models = modelLines(h.heatUp);
      const bands = OUTDOOR_BANDS.filter(([, a, b]) => b > x0 && a < x1).map(([k, a, b], i) => {
        const l = px2(a === -Infinity ? x0 : a);
        const w = px2(b === Infinity ? x1 : b) - l;
        return `<i class="band${i % 2 ? " alt" : ""}" style="left:${l.toFixed(2)}%;width:${w.toFixed(2)}%"><small>${esc(tr(BAND_LABELS[k]))}</small></i>`;
      }).join("");
      const lines = models.filter((m) => m.to > x0 && m.from < x1).map(
        (m) => `<path class="mdl" d="M${px2(m.from).toFixed(2)} ${py(m.y).toFixed(2)}H${px2(m.to).toFixed(2)}" vector-effect="non-scaling-stroke"></path>`
      ).join("");
      this._learnDetail.warm = [];
      const dots = pts.map((p, i) => {
        const r = p.r;
        const when = dayTime(r.start);
        let text = `${when} · ${r.area || ""}: ${tr("{from}° to {to}° in {min} min", { from: fmt(r.start_temp), to: fmt(r.target), min: r.rise_min })}`;
        const over = num(r.overshoot);
        if (over !== null) text += ` · ${tr("overshoot")} ${over >= 0 ? "+" : ""}${fmt(over)}°`;
        text += ` · ${tr("{n}° outside", { n: fmt(p.x) })}`;
        if (!p.used) text += `. ${skipText(r.invalid_reasons || [])}`;
        this._learnDetail.warm.push(text);
        if (p.x < x0 || p.x > x1) return "";
        return `<button class="dot${p.used ? "" : " hollow"}" data-g="warm" data-i="${esc(i)}" style="left:${px2(p.x).toFixed(2)}%;top:${py(p.y).toFixed(2)}%;--c:${esc(color(r.area || ""))}" aria-label="${esc(text)}"></button>`;
      }).join("");
      const area = `${bands}<svg viewBox="0 0 100 100" preserveAspectRatio="none">${lines}</svg>${dots}`;
      const ticks = this._outdoorTicks(x0, x1, zoomed);
      const legend = `<div class="blegend">${rooms.map((a) => `<span class="lg"><i class="dotkey" style="--c:${esc(color(a))}"></i>${esc(a)}</span>`).join("")}<span class="lg"><i class="dotkey hollow"></i>${esc(tr("Not used"))}</span>${models.length ? `<span class="lg"><i class="set"></i>${esc(tr("Model"))}</span>` : ""}</div>`;
      const bar = this._learnZoomBar("warm", `${fmt(x0, 1)}° – ${fmt(x1, 1)}°`, [tr("Colder"), tr("Warmer")]);
      const body = bar + this._lplotHtml([y1, Math.round(y1 / 2), 0], area, ticks, 0, "warm") + legend;
      const skipped = pts.filter((p) => !p.used).map((p) => mainSkip(p.r.invalid_reasons || []));
      const counts = {};
      skipped.forEach((x) => counts[x] = (counts[x] || 0) + 1);
      const top = Object.keys(counts).sort((a, b) => counts[b] - counts[a])[0];
      const caption = [
        tr("Dashed line: what the model expects per outdoor band. Tap a dot for that warm-up."),
        top ? tr("{n} not used, mostly: {reason}.", { n: skipped.length, reason: top }) : ""
      ].filter(Boolean).join(" ");
      return this._lsecHtml(
        tr("Minutes to target vs outdoor °C"),
        tr("{n} days", { n: HISTORY_DAYS }),
        body,
        caption,
        "warm"
      );
    },
    _overshootGraphHtml(h) {
      const { bars, changes } = overshootBars(
        h.records.filter((r) => Date.now() - new Date(r.start).getTime() < HISTORY_DAYS * 864e5)
      );
      const rooms = [...new Set(bars.map((r) => r.area || ""))].sort();
      const title = rooms.length === 1 && rooms[0] ? tr("Overshoot per warm-up: {room}", { room: rooms[0] }) : tr("Overshoot per warm-up");
      if (!bars.length)
        return `<div class="lsec"><h4>${esc(title)}</h4><div class="hint">${esc(tr("No warm-ups with an overshoot yet."))}</div></div>`;
      const vals = bars.map((r) => Number(r.overshoot));
      const hi = niceMax(vals, 0.2, 0.4);
      const lo = Math.min(-0.2, Math.floor(Math.min(...vals) / 0.2) * 0.2);
      const py = (v) => (hi - v) / (hi - lo) * 100;
      const [a, b] = this._learnWin("over", [0, bars.length], INDEX_MIN_ZOOM, true);
      const slot = 100 / (b - a);
      const color = (area) => PALETTE[rooms.indexOf(area) % PALETTE.length];
      this._learnDetail.over = [];
      const cols = bars.map((r, i) => {
        const v = Number(r.overshoot);
        const top = v >= 0 ? py(v) : py(0);
        const height = Math.abs(py(v) - py(0));
        const ki = num(r.params && r.params.ki);
        const text = `${dayTime(r.start)} · ${r.area || ""}: ${tr("overshoot")} ${v >= 0 ? "+" : ""}${fmt(v)}°${ki !== null ? ` · Ki ${fmt(ki, 2)}` : ""}`;
        this._learnDetail.over.push(text);
        if (i < a || i >= b) return "";
        return `<button class="obar" data-g="over" data-i="${esc(i)}" style="left:${((i - a) * slot + slot * 0.2).toFixed(2)}%;width:${(slot * 0.6).toFixed(2)}%;top:${top.toFixed(2)}%;height:${height.toFixed(2)}%;--c:${esc(color(r.area || ""))}" aria-label="${esc(text)}"></button>`;
      }).join("");
      const zero = `<b class="zero" style="top:${py(0).toFixed(2)}%"></b>`;
      const steady = `<i class="steady" style="top:${py(STEADY_BAND).toFixed(2)}%;height:${(Number(py(-STEADY_BAND)) - Number(py(STEADY_BAND))).toFixed(2)}%"><small>${esc(tr("steady ±{n}°", { n: STEADY_BAND }))}</small></i>`;
      const marks = changes.map((c2, i) => {
        if (c2.at < a || c2.at > b) return "";
        const label = i === changes.length - 1 ? `<small>${esc(`${c2.name} ${fmt(c2.from, 2)} → ${fmt(c2.to, 2)}`)}</small>` : "";
        return `<b class="mark" style="left:${((c2.at - a) * slot).toFixed(2)}%">${label}</b>`;
      }).join("");
      const ticks = [this._shortDate(bars[a].start), this._shortDate(bars[b - 1].start)];
      const labels = [hi, (hi + lo) / 2, lo].map((v) => fmt(v));
      const legend = rooms.length > 1 ? `<div class="blegend">${rooms.map((a2) => `<span class="lg"><i class="dotkey" style="--c:${esc(color(a2))}"></i>${esc(a2)}</span>`).join("")}</div>` : "";
      const since = sinceChange(bars, changes);
      const c = changes[changes.length - 1];
      const caption = since ? tr("Since {name} {from} → {to}: {count}, average overshoot {avg}° (before: {before}°).", {
        name: c.name,
        from: fmt(c.from, 2),
        to: fmt(c.to, 2),
        count: trPlural(since.n, "{n} warm-up", "{n} warm-ups"),
        avg: fmt(since.avg),
        before: fmt(since.before)
      }) : tr("Average overshoot {avg}° over {count}; steady is within ±{band}°.", {
        avg: fmt(vals.reduce((s, v) => s + v, 0) / vals.length),
        count: trPlural(bars.length, "{n} warm-up", "{n} warm-ups"),
        band: STEADY_BAND
      });
      return this._lsecHtml(
        title,
        tr("PID check"),
        this._learnZoomBar("over", ticks.join(" – "), [tr("Older"), tr("Newer")]) + this._lplotHtml(labels, `${steady}${zero}${cols}${marks}`, ticks, 0, "over") + legend,
        caption,
        "over"
      );
    },
    _nightGraphHtml(h) {
      const nights = nightErrors(h.nights);
      const title = tr("Night model: forecast vs morning");
      if (!nights.length)
        return `<div class="lsec"><h4>${esc(title)}</h4><div class="hint">${esc(tr("No predicted nights yet."))}</div></div>`;
      const m = Math.max(
        0.6,
        Math.ceil(Math.max(...nights.map((n) => Math.abs(Number(n.prediction_error)))) / 0.3) * 0.3
      );
      const py = (v) => (m - v) / (2 * m) * 100;
      const [a, b] = this._learnWin("night", [0, NIGHTS_PROVEN], INDEX_MIN_ZOOM, true);
      this._learnDetail.night = [];
      const dots = nights.map((n, i) => {
        const e = Number(n.prediction_error);
        const text = `${this._shortDate(n.start)}: ${e >= 0 ? tr("ended {n}° above the prediction", { n: fmt(Math.abs(e)) }) : tr("ended {n}° below the prediction", { n: fmt(Math.abs(e)) })}`;
        this._learnDetail.night.push(text);
        if (i < a || i >= b) return "";
        return `<button class="dot night" data-g="night" data-i="${esc(i)}" style="left:${((i + 0.5 - a) / (b - a) * 100).toFixed(2)}%;top:${py(e).toFixed(2)}%" aria-label="${esc(text)}"></button>`;
      }).join("");
      const band = `<i class="steady" style="top:${py(NIGHT_TARGET).toFixed(2)}%;height:${(Number(py(-NIGHT_TARGET)) - Number(py(NIGHT_TARGET))).toFixed(2)}%"></i><b class="zero" style="top:${py(0).toFixed(2)}%"></b>`;
      const rest = nights.length < b ? `<i class="tocome" style="left:${(Math.max(0, nights.length - a) / (b - a) * 100).toFixed(2)}%"><small>${esc(tr("to come"))}</small></i>` : "";
      const st = nightStats(nights);
      const stats = tr("Average error {avg}°, {where} the {target}° target. Worst night {worst}°.", {
        avg: fmt(st.avg),
        where: Math.round(st.avg * 100) / 100 <= NIGHT_TARGET ? tr("inside") : tr("outside"),
        target: NIGHT_TARGET,
        worst: fmt(st.worst)
      });
      const caption = `${stats} ${tr("Above 0: ended warmer than predicted; below 0: colder.")}`;
      const shown = nights.slice(a, b);
      const dates = shown.map((n) => this._shortDate(n.start));
      const ticks = dates.length > 1 ? [dates[0], dates[dates.length - 1]] : dates;
      return this._lsecHtml(
        title,
        tr("{n} of {total} nights", { n: nights.length, total: NIGHTS_PROVEN }),
        this._learnZoomBar("night", ticks.length ? ticks.join(" – ") : `${a + 1} – ${b}`, [tr("Older"), tr("Newer")]) + this._lplotHtml(
          [m, 0, -m].map((v) => fmt(v)),
          `${band}${rest}${dots}`,
          ticks,
          shown.length ? (1 - (Math.min(nights.length, b) - a - 0.5) / (b - a)) * 100 : 0,
          "night"
        ),
        caption,
        "night"
      );
    },
    _curveGraphHtml(h) {
      const { pts, line } = curvePoints(h.curve, h.records);
      const title = tr("Heating curve: flow °C");
      if (pts.length < 2)
        return `<div class="lsec"><h4>${esc(title)}</h4><div class="hint">${esc(tr("Not enough measurements of the flow yet."))}</div></div>`;
      const full = outdoorScale(pts.map((p) => p.x));
      const [x0, x1] = this._learnWin("curve", full, OUTDOOR_MIN_ZOOM);
      const zoomed = x0 !== full[0] || x1 !== full[1];
      const xs = pts.map((p) => p.x);
      const from = Math.min(...xs);
      const to = Math.max(...xs);
      const ys = pts.map((p) => p.y).concat(line ? [line.at(from), line.at(to)] : []);
      const y0 = Math.floor(Math.min(...ys) / 10) * 10;
      const y1 = Math.max(Math.ceil(Math.max(...ys) / 10) * 10, y0 + 20);
      const px2 = (x) => (x - x0) / (x1 - x0) * 100;
      const py = (y) => (y1 - y) / (y1 - y0) * 100;
      this._learnDetail.curve = [];
      const dots = pts.map((p, i) => {
        const text = `${this._shortDate(p.r.start)}: ${tr("flow {n}° at {out}° outside", { n: fmt(p.y), out: fmt(p.x) })}`;
        this._learnDetail.curve.push(text);
        if (p.x < x0 || p.x > x1) return "";
        return `<button class="dot curve" data-g="curve" data-i="${esc(i)}" style="left:${px2(p.x).toFixed(2)}%;top:${py(p.y).toFixed(2)}%" aria-label="${esc(text)}"></button>`;
      }).join("");
      const f0 = Math.max(from, x0);
      const f1 = Math.min(to, x1);
      const fit = line && f0 < f1 ? `<svg viewBox="0 0 100 100" preserveAspectRatio="none"><path class="fit" d="M${px2(f0).toFixed(2)} ${py(line.at(f0)).toFixed(2)}L${px2(f1).toFixed(2)} ${py(line.at(f1)).toFixed(2)}" vector-effect="non-scaling-stroke"></path></svg>` : "";
      const ticks = this._outdoorTicks(x0, x1, zoomed);
      let caption = tr("Not enough measurements for a line yet.");
      if (line) {
        const at = Math.min(to, Math.max(from, 5));
        caption = tr("Estimated flow temperature the room holds at {out}° outside: about {n}°.", {
          out: fmt(at, 0),
          n: fmt(line.at(at), 0)
        });
      }
      return this._lsecHtml(
        title,
        tr("{n} measurements", { n: pts.length }),
        this._learnZoomBar("curve", `${fmt(x0, 1)}° – ${fmt(x1, 1)}°`, [tr("Colder"), tr("Warmer")]) + this._lplotHtml([y1, Math.round((y0 + y1) / 2), y0], `${dots}${fit}`, ticks, 0, "curve"),
        caption,
        "curve"
      );
    },
    // The coast after top-ups (the room keeps rising once the burner is off), a small table per room.
    _holdTables(entityId, table) {
      const head = `<span></span><span>${esc(tr("Coast"))}</span><span>${esc(tr("Top-ups"))}</span><span>${esc(tr("Predicted within"))}</span>`;
      return table.map((r) => {
        const rows = r.rows.map(
          (x) => `<span>${esc(tr(x.label))}</span><span>${x.coast === null ? "" : esc(`${fmt(x.coast, 2)}°`)}</span><span>${esc(x.n)}</span><span>${x.within === null ? "" : esc(`${fmt(x.within, 2)}°`)}</span>`
        ).join("");
        const title = `${r.room}, ${trPlural(r.topUps, "{n} top-up", "{n} top-ups")}`;
        return `<div class="lhold" role="button" data-e="${esc(entityId)}"><b>${esc(title)}</b><div class="ltable">${head}${rows}</div></div>`;
      }).join("");
    },
    // What the other models learned, as one line each: the hold profile and the boiler's minimum power.
    _learnModels(L) {
      const hs = this._state(L.hold);
      const table = holdTable(hs && hs.attributes.rooms, HOLD_BLOCKS);
      const hold = table.length ? this._holdTables(L.hold, table) : "";
      const lines = [
        ...table.length ? [] : [["hold", "mdi:chart-timeline-variant", "text"]],
        ["minpower", "mdi:fire-circle", "text"]
      ].map(([k, icon, attr]) => {
        const s = this._state(L[k]);
        const text = s && s.attributes[attr];
        return text ? this._learnLine(L[k], icon, String(text).replace(/^- /, "")) : "";
      }).join("");
      return hold || lines ? `<div class="lsec"><h4>${esc(tr("What it learned"))}</h4>${hold}${lines}</div>` : "";
    }
  };

  // src/presets.js
  var PresetsMixin = {
    // -------------------------------------------------------- presets dialog
    // Rooms by presets: a temperature per room or not used (Off there); add,
    // rename, colour and remove presets. Saved with set_presets.
    // `back` (from the schedule editor) runs instead of closing, with what was saved, if anything.
    _presetsDialog(back = null) {
      const rooms = this._houseRooms(this._rooms()).filter((r) => {
        const s = this._state(r.entity);
        return s && Array.isArray(s.attributes.presets);
      });
      if (!rooms.length) return;
      const first = this._state(rooms[0].entity).attributes;
      const st = {
        rooms,
        presets: first.presets.map((p, i) => ({
          id: p.id,
          name: p.name,
          color: p.color || PRESET_COLORS[p.id] || PALETTE[(i - 2 + PALETTE.length) % PALETTE.length]
        })),
        temps: Object.fromEntries(
          rooms.map((r) => [
            r.entity,
            Object.fromEntries(this._state(r.entity).attributes.presets.map((p) => [p.id, p.temperature]))
          ])
        ),
        cell: null,
        head: null,
        back
      };
      this._pd = st;
      this._renderPresets();
    },
    _renderPresets() {
      const st = this._pd;
      const rooms = st.rooms;
      const editor = st.head !== null ? presetHeadEditor(st.presets[st.head]) : st.cell ? presetCellEditor(st) : "";
      const html = `${this._head(tr("Presets"), tr("Heating system"))}
        <div class="pgrid" style="grid-template-columns: minmax(90px,1.4fr) repeat(${st.presets.length}, minmax(64px,1fr))">
          <span></span>${st.presets.map((p, i) => `<button class="ph" data-h="${esc(i)}"><i style="background:${esc(p.color)}"></i>${esc(p.name)}</button>`).join("")}
          ${rooms.map((r) => `<span class="rn">${esc(r.label)}</span>${st.presets.map((p) => presetCell(st, r, p)).join("")}`).join("")}
        </div>
        <div class="hint">${esc(tr("Tap a temperature to change it, or a preset to rename it, pick its colour or remove it. Not used means Off in that room."))}</div>
        ${editor}
        <div class="opt" style="cursor:default"><span><b>${esc(tr("Off"))}</b><small>${esc(tr("uses the system off temperature for every room"))}</small></span></div>
        <div class="dbtns"><button class="btn addp"${st.presets.length >= 10 ? " disabled" : ""}>${esc(tr("+ Add preset"))}</button><button class="btn primary save">${esc(tr("Save"))}</button></div>`;
      this._openDialog(html, (d) => {
        this._wirePresets(d);
        if (st.back) this._dismiss = () => st.back();
      });
    },
    _wirePresets(d) {
      const st = this._pd;
      d.querySelectorAll(".cell").forEach(
        (c) => c.addEventListener("click", () => {
          st.cell = [c.dataset.e, c.dataset.p];
          st.head = null;
          this._renderPresets();
        })
      );
      d.querySelectorAll(".ph").forEach(
        (c) => c.addEventListener("click", () => {
          st.head = Number(c.dataset.h);
          st.cell = null;
          this._renderPresets();
        })
      );
      this._wirePresetCell(d);
      this._wirePresetHead(d);
      d.querySelector(".addp").addEventListener("click", () => this._addPreset());
      d.querySelector(".save").addEventListener("click", () => this._savePresets());
    },
    // Clamp to the room's range and snap to its step
    _presetClamp(e, v) {
      const s = this._state(e).attributes;
      const inc = s.target_temp_step || 0.5;
      const snapped = Math.round(v / inc) * inc;
      return Math.round(Math.min(s.max_temp ?? 30, Math.max(s.min_temp ?? 5, snapped)) * 100) / 100;
    },
    // The selected cell's editor: step, type, or not used.
    _wirePresetCell(d) {
      const st = this._pd;
      const paint2 = () => {
        const [e, pid] = st.cell;
        const v = st.temps[e][pid];
        const inp = d.querySelector(".cval input");
        if (inp) inp.value = fmt(v);
        d.querySelectorAll(".cell.sel").forEach((c) => {
          c.textContent = `${fmt(v)}°`;
        });
      };
      const step = (dir) => {
        const [e, pid] = st.cell;
        const s = this._state(e).attributes;
        st.temps[e][pid] = this._presetClamp(e, st.temps[e][pid] + dir * (s.target_temp_step || 0.5));
        paint2();
      };
      holdRepeat(d.querySelector(".cdown"), () => step(-1));
      holdRepeat(d.querySelector(".cup"), () => step(1));
      const typed = d.querySelector(".cval input");
      if (typed) {
        typed.addEventListener("focus", () => typed.select());
        typed.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter") typed.blur();
        });
        typed.addEventListener("change", () => {
          const [e, pid] = st.cell;
          const v = typedTemp(typed.value);
          if (v !== null) st.temps[e][pid] = this._presetClamp(e, v);
          paint2();
        });
      }
      const nu = d.querySelector(".cedit .nu");
      if (nu)
        nu.addEventListener("click", () => {
          const [e, pid] = st.cell;
          st.temps[e][pid] = st.temps[e][pid] === null ? num(this._state(e).attributes.presets.find((p) => p.id === "eco").temperature) ?? 18 : null;
          this._renderPresets();
        });
    },
    // The selected preset's editor: name, colour, remove.
    _wirePresetHead(d) {
      const st = this._pd;
      const name = d.querySelector(".pname");
      if (name)
        name.addEventListener("change", () => {
          st.presets[st.head].name = name.value.trim() || st.presets[st.head].name;
          this._renderPresets();
        });
      const color = d.querySelector(".pcolor");
      if (color)
        color.addEventListener("change", () => {
          st.presets[st.head].color = color.value;
          this._renderPresets();
        });
      const rm = d.querySelector(".premove");
      if (rm)
        rm.addEventListener("click", () => {
          const p = st.presets.splice(st.head, 1)[0];
          Object.values(st.temps).forEach((t) => delete t[p.key || p.id]);
          st.head = null;
          this._renderPresets();
        });
    },
    _addPreset() {
      const st = this._pd;
      const key = `new${Date.now()}`;
      st.presets.push({
        key,
        name: tr("Preset {n}", { n: st.presets.length + 1 }),
        color: PALETTE[st.presets.length % PALETTE.length]
      });
      Object.values(st.temps).forEach((t) => {
        t[key] = null;
      });
      st.head = st.presets.length - 1;
      st.cell = null;
      this._renderPresets();
    },
    async _savePresets() {
      const st = this._pd;
      const ids = newPresetIds(st.presets);
      const presets = st.presets.map((p) => ({ id: p.key ? ids[p.key] : p.id, name: p.name, color: p.color }));
      const temperatures = Object.fromEntries(
        Object.entries(st.temps).map(([e, t]) => [
          e,
          Object.fromEntries(Object.entries(t).map(([k, v]) => [ids[k] || k, v]))
        ])
      );
      if (!await this._call(INTEGRATION, "set_presets", { presets, temperatures })) return;
      if (st.back) st.back({ presets, temperatures });
      else this._closeDialog();
    }
  };

  // src/rows.js
  var RowsMixin = {
    // Rows: rebuild only when the set of rooms changes, else update in place.
    _updateRooms(rooms, b) {
      const visible = rooms.filter((r) => {
        if (this._config.show_off !== false) return true;
        const s = this._state(r.entity);
        return !s || s.state !== "off" || r.entity === this._winnerEntity;
      });
      const key = visible.map((r) => `${r.entity}|${r.label}`).join(",");
      if (key !== this._rowKey) this._buildRows(visible, key);
      const ctx = { heating: b.heating, pumping: b.pumping, offline: b.offline, winner: this._winnerEntity };
      visible.forEach((r) => this._updateRow(r, ctx));
      this._single = visible.length === 1 ? visible[0].entity : null;
      this._el.card.classList.toggle("single", !!this._single);
      if (this._single) this._mirrorSingle();
    },
    // One room: mirror its Heat/Off button into the header.
    _mirrorSingle() {
      const e = this._el;
      const f = this._rows.get(this._single).refs;
      e.hmicon.setAttribute("icon", f.micon.getAttribute("icon"));
      e.hmode.title = f.mode.title;
      e.hmode.disabled = f.mode.disabled;
      e.hmode.classList.toggle("heat", f.row.classList.contains("heat"));
      e.hmode.classList.toggle("paused", f.row.classList.contains("paused"));
      e.hmode.classList.toggle("follows", f.row.classList.contains("follows"));
    },
    _buildRows(rooms, key) {
      const box = this._el.rooms;
      const keep = new Set(rooms.map((r) => r.entity));
      this._rows.forEach((r, id) => {
        if (!keep.has(id)) {
          clearTimeout(r.timer);
          clearTimeout(r.clear);
          this._rows.delete(id);
        }
      });
      box.innerHTML = rooms.length ? "" : `<div class="empty">${esc(tr("No rooms found"))}</div>`;
      rooms.forEach((room) => {
        const row = document.createElement("div");
        row.className = "row";
        row.innerHTML = `
        <div class="rgrid">
          <div class="rinfo">
            <div class="rname">${esc(room.label)}</div>
            <div class="rrole"><ha-icon class="ricon" icon="mdi:fire"></ha-icon><span class="rtext"></span></div>
            <div class="rsched"><ha-icon class="sicon" icon="mdi:clock-outline"></ha-icon><span class="stext"></span></div>
          </div>
          <div class="rcur" title="${esc(tr("Room temperature"))}"><ha-icon icon="mdi:thermometer"></ha-icon><span class="rcurv"></span></div>
          <div class="set">
            <button class="adj down" title="${esc(tr("Lower"))}"><ha-icon icon="mdi:minus"></ha-icon></button>
            <div class="rtgt"></div>
            <button class="adj up" title="${esc(tr("Raise"))}"><ha-icon icon="mdi:plus"></ha-icon></button>
          </div>
          <button class="mode"><ha-icon class="micon" icon="mdi:radiator-off"></ha-icon></button>
        </div>
        <div class="strip"></div>
        <div class="nsbox">
          <p>${esc(tr("Targets can't be changed until this room has a schedule, or you take it over yourself."))}</p>
          <div class="nsbtns"><button class="btn primary make">${esc(tr("Make schedule"))}</button><button class="btn mine">${esc(tr("Scheduling off"))}</button></div>
        </div>`;
        const q = (s) => row.querySelector(s);
        const refs = {
          row,
          ricon: q(".ricon"),
          rtext: q(".rtext"),
          cur: q(".rcurv"),
          tgt: q(".rtgt"),
          up: q(".up"),
          down: q(".down"),
          mode: q(".mode"),
          micon: q(".micon"),
          sched: q(".rsched"),
          sicon: q(".sicon"),
          stext: q(".stext"),
          strip: q(".strip")
        };
        const prev = this._rows.get(room.entity);
        const state = {
          refs,
          pending: prev ? prev.pending : null,
          timer: prev ? prev.timer : null,
          clear: prev ? prev.clear : null,
          room
        };
        this._rows.set(room.entity, state);
        q(".rinfo").addEventListener("click", () => this._moreInfo(room.entity));
        holdRepeat(refs.up, () => this._adjust(room.entity, 1));
        holdRepeat(refs.down, () => this._adjust(room.entity, -1));
        refs.mode.addEventListener("click", () => this._modeTap(room.entity));
        refs.tgt.addEventListener("click", () => this._targetTap(room.entity));
        refs.sched.addEventListener("click", (ev) => {
          ev.stopPropagation();
          const a = (this._state(room.entity) || {}).attributes || {};
          if (["active", "suspended", "off"].includes(a.schedule_state) && a.schedule) this._editor(room.entity);
        });
        q(".make").addEventListener("click", () => this._makeDialog(room.entity));
        q(".mine").addEventListener(
          "click",
          () => this._call(INTEGRATION, "set_schedule", { entity_id: room.entity, scheduling: "off" })
        );
        box.appendChild(row);
      });
      this._rowKey = key;
    },
    _updateRow(room, ctx) {
      const r = this._rows.get(room.entity);
      if (!r) return;
      r.room = room;
      const st = this._rowState(r, room, ctx);
      const { role, icon, along: along2 } = rowRole(st, ctx);
      const shown = st.follows && role === "Reached" ? "Reached · heats along only" : role;
      this._rowText(r.refs, st, tr(shown), icon);
      this._rowSchedule(r.refs, st);
      this._rowButtons(r.refs, st);
      this._rowClasses(r, st, { along: along2, waiting: role === "Waits to heat along" });
    },
    // Everything a room row shows, worked out from the room's state.
    _rowState(r, room, ctx) {
      const s = this._state(room.entity);
      const unavailable = isBad(s) || !s;
      const a = s ? s.attributes : {};
      const isOff = !unavailable && s.state === "off";
      const reason = this._pauseReason(room);
      const paused = !!reason && !isOff;
      settlePending(r, a);
      return {
        a,
        unavailable,
        isOff,
        reason,
        paused,
        target: this._rowTarget(r, a, isOff),
        ...tempRange(a),
        below: isBelow(a),
        isWinner: ctx.winner === room.entity,
        // The integration's role when it sends one, else worked out here.
        own: this._roleOf(room),
        follows: !unavailable && !isOff && !paused && a.drives_heat_source === false
      };
    },
    // An off room shows where + starts: its room temperature, or with a schedule what that says.
    _rowTarget(r, a, isOff) {
      if (r.pending !== null) return r.pending;
      return isOff ? this._offTarget(r.room, a) : a.temperature;
    },
    _rowText(f, st, role, icon) {
      f.rtext.textContent = role;
      f.ricon.setAttribute("icon", icon);
      f.cur.textContent = `${fmt(st.a.current_temperature)}°`;
      f.tgt.textContent = `${fmt(st.target)}°`;
      f.micon.setAttribute("icon", st.isOff ? "mdi:radiator-off" : "mdi:radiator");
      f.mode.title = st.isOff ? tr("Turn heating on") : st.follows ? tr("Heats along only: never starts the boiler. Tap to turn heating off") : tr("Turn heating off");
    },
    _rowSchedule(f, st) {
      const a = st.a;
      const sched = decisionLine(a) || this._schedLine(a, !st.isOff, st.follows);
      f.sched.classList.toggle("show", !!sched);
      f.sched.className = `rsched${sched ? ` show ${sched.cls}` : ""}`;
      f.stext.textContent = sched ? sched.text : "";
      f.sicon.setAttribute("icon", sched ? sched.icon : "mdi:clock-outline");
      this._strip(f.strip, a);
      const noSchedule = ["none", "blocked"].includes(a.schedule_state);
      const scheduledRoom = a.schedule_state === "active" || a.schedule_state === "suspended";
      f.tgt.classList.toggle("tap", !noSchedule && !st.unavailable);
      f.tgt.title = noSchedule ? "" : scheduledRoom ? tr("Keep this until…") : tr("Set the temperature and for how long");
    },
    // An off room can always be raised: above the room temperature turns it on
    _rowButtons(f, st) {
      const locked = st.unavailable || ["none", "blocked"].includes(st.a.schedule_state);
      const target = num(st.target);
      f.down.disabled = locked || st.isOff || target === null || target <= st.min;
      f.up.disabled = locked || target === null || target >= st.max;
      f.mode.disabled = st.unavailable;
    },
    _rowClasses(r, st, { along: along2, waiting }) {
      const cls = r.refs.row.classList;
      const on = !st.isOff && !st.unavailable;
      cls.toggle("win", st.isWinner && !st.paused && on);
      cls.toggle("along", along2);
      cls.toggle("waiting", waiting);
      cls.toggle("heat", on);
      cls.toggle("follows", st.follows);
      cls.toggle("off", st.isOff);
      cls.toggle("paused", st.paused);
      cls.toggle("away", st.paused && st.reason === "away");
      cls.toggle("pending", r.pending !== null);
      cls.toggle("unavailable", st.unavailable);
      cls.toggle("nosched", st.a.schedule_state === "none");
      cls.toggle("manual", !!st.a.override || !!st.a.manual);
    },
    // The schedule line under a room's role: { text, icon, cls } or null (a room without schedules).
    _schedLine(a, on = true, follows = false) {
      const st = a.schedule_state;
      if (st === void 0) return null;
      const P = presetMap(a);
      const name = (id) => P[id] ? P[id].name : id;
      if (st === "none")
        return {
          text: tr("No schedule · holds {temp}", { temp: degrees(a.temperature) }),
          icon: "mdi:alert",
          cls: "none"
        };
      if (st === "blocked")
        return {
          text: tr("Schedules can't be read · holds {temp}", { temp: degrees(a.temperature) }),
          icon: "mdi:alert",
          cls: "none"
        };
      if (st === "off") return this._manualLine(a.manual, on, name, follows);
      if (st === "suspended")
        return { text: tr("Suspended · holds {temp}", { temp: degrees(a.temperature) }), icon: "mdi:pause", cls: "susp" };
      if (a.override) return this._overrideLine(a.override, name);
      if (a.sun_assist) return sunLine(a, name);
      return presetLine(a, P, name);
    },
    // Scheduling off: the room is the user's, maybe with a change by hand that ends. A room that only heats
    // along can't be warmed by hand alone, so it says what it waits for.
    _manualLine(m, on, name, follows) {
      if (!m) {
        const text2 = follows ? tr("Warms up when another room heats the boiler") : tr("Scheduling off · you control it");
        return { text: text2, icon: "mdi:account-cog-outline", cls: "mine" };
      }
      const back = m.restore.on ? m.restore.preset ? name(m.restore.preset) : degrees(m.restore.target) : tr("Off");
      const text = m.until ? on ? tr("Until {time}, then {back}", { time: this._when(m.until), back }) : tr("Off until {time}, then {back}", { time: this._when(m.until), back }) : on ? tr("By hand until you change it") : tr("Off until you change it");
      return { text, icon: "mdi:hand-back-right-outline", cls: "manual" };
    },
    _overrideLine(o, name) {
      const what = o.preset ? name(o.preset) : tr("Manual {temp}", { temp: degrees(o.target) });
      const until = o.until ? tr("until {time}", { time: this._when(o.until) }) : tr("until you change it");
      return {
        text: `${what} ${until}${o.keep_when_away ? ` · ${tr("stays when away")}` : ""}`,
        icon: "mdi:hand-back-right-outline",
        cls: "manual"
      };
    },
    // Today strip: the schedule's blocks in preset colours, the change by hand
    // (hatched) and the sun assist wait on top, and a now marker.
    _strip(el, a) {
      const blocks = a.schedule_state ? todayBlocks(a.schedule) : [];
      el.classList.toggle("show", blocks.length > 0);
      if (!blocks.length) {
        el.innerHTML = "";
        return;
      }
      const P = presetMap(a);
      const now = /* @__PURE__ */ new Date();
      const nowMin = now.getHours() * 60 + now.getMinutes();
      const pct = (m) => `${Math.max(0, Math.min(1440, m)) / 1440 * 100}%`;
      const box = (from, to, cls, bg = "") => `<i class="${esc(cls)}" style="left:${pct(from)};width:${pct(to - from)}${bg ? `;background:${esc(bg)}` : ""}"></i>`;
      let html = blocks.map(([from, to, p]) => {
        const notUsed = p !== "off" && P[p] && P[p].temperature === null;
        return box(from, to, "blk", esc(notUsed ? P.off.color : (P[p] || P.off).color));
      }).join("");
      const untilMin = (iso) => {
        if (!iso) return 1440;
        const d = new Date(iso);
        return d.toDateString() === now.toDateString() ? d.getHours() * 60 + d.getMinutes() : 1440;
      };
      if (a.override) html += box(nowMin, untilMin(a.override.until), "over");
      else if (a.sun_assist) html += box(nowMin, untilMin(a.sun_assist.check_at), "sunwait");
      html += `<i class="now" style="left:${pct(nowMin)}"></i>`;
      el.innerHTML = html;
    },
    _when(iso) {
      const d = new Date(iso);
      if (isNaN(d.getTime())) return "";
      const today = /* @__PURE__ */ new Date();
      if (d.toDateString() === today.toDateString()) return hhmm(iso);
      return `${d.toLocaleDateString(dateLocale(), { weekday: "short" })} ${hhmm(iso)}`;
    },
    // The integration's guest mode switch (only there with the Guest mode feature on).
    _guestEntity() {
      const ents = this._hass.entities || {};
      const id = Object.keys(ents).find(
        (k) => k.startsWith("switch.") && ents[k].platform === INTEGRATION && ents[k].translation_key === "guest_mode"
      );
      return id || null;
    },
    // A service call whose refusal (a room without a schedule, say) is shown.
    // True when it went through.
    async _call(domain, service, data) {
      try {
        await this._hass.callService(domain, service, data);
        return true;
      } catch (err) {
        const ev = new Event("hass-notification", { bubbles: true, composed: true });
        ev.detail = { message: err && err.message || String(err) };
        this.dispatchEvent(ev);
        return false;
      }
    },
    _suspendTap() {
      const anyRoom = this._houseRooms(this._rooms()).find((r) => {
        const s = this._state(r.entity);
        return s && s.attributes.schedule_state !== void 0;
      });
      const susp = !!anyRoom && this._state(anyRoom.entity).attributes.schedules_suspended === true;
      this._call(INTEGRATION, susp ? "resume_schedules" : "suspend_schedules", {});
    }
  };

  // src/schedule-drag.js
  var ScheduleDragMixin = {
    // Drag a preset, a day's name or a bar.
    _wireWideDrag(d) {
      const ed = this._ed;
      d.querySelectorAll("[data-tool], .choice").forEach((c) => {
        c.addEventListener("pointerdown", (ev) => this._presetDown(ev, c, c.dataset.tool || c.dataset.p));
      });
      d.querySelectorAll(".lane .dl").forEach((lab) => {
        lab.addEventListener("pointerdown", (ev) => this._dayDown(ev, lab, Number(lab.dataset.d)));
      });
      d.querySelectorAll(".bar.ed").forEach((bar) => {
        bar.addEventListener("pointerdown", (ev) => this._barDown(ev, bar, Number(bar.dataset.d)));
      });
      d.querySelectorAll("[data-tool]").forEach(
        (c) => c.addEventListener("click", () => {
          if (this._dragged()) return;
          ed.tool = ed.tool === c.dataset.tool ? null : c.dataset.tool;
          this._renderWide();
        })
      );
    },
    // The selected block's times, preset, split and remove.
    _wireWideBlock(d, sd, si, palette) {
      const ed = this._ed;
      d.querySelectorAll(".trow .adj").forEach(
        (btn) => btn.addEventListener("click", () => {
          this._shift(Number(btn.dataset.t), Number(btn.dataset.d) * SNAP);
          this._renderWide();
        })
      );
      d.querySelectorAll(".choice").forEach(
        (c) => c.addEventListener("click", () => {
          if (this._dragged()) return;
          ed.days[sd][si][2] = c.dataset.p;
          if (c.dataset.p === "off") ed.days[sd][si].length = 3;
          ed.days[sd] = merge(ed.days[sd]);
          ed.sel = [sd, Math.min(si, ed.days[sd].length - 1)];
          this._renderWide();
        })
      );
      wireBy(d, ed.days[sd][si], () => this._renderWide());
      d.querySelector(".split").addEventListener("click", () => {
        const bl = ed.days[sd];
        const [a, e, p] = bl[si];
        const at = Math.min(e - SNAP, Math.max(a + SNAP, snap((a + e) / 2)));
        const other = palette.find((k) => k !== p && k !== "off") || "off";
        ed.days[sd] = splitAt(bl, si, (a + e) / 2, other);
        ed.sel = [sd, ed.days[sd].findIndex(([x, y]) => x <= at && at < y)];
        this._renderWide();
      });
      d.querySelector(".rmblock").addEventListener("click", () => {
        const bl = ed.days[sd];
        bl[si][2] = si > 0 ? bl[si - 1][2] : bl[si + 1][2];
        bl[si].length = 3;
        ed.days[sd] = merge(bl);
        ed.sel = [sd, Math.max(0, si - 1)];
        this._renderWide();
      });
    },
    // Copy day to: tap a day to copy, tap it again to undo that copy
    _wireCopyDay(d, sd) {
      const ed = this._ed;
      d.querySelector(".copyday").addEventListener("click", () => {
        const box = d.querySelector(".copyto");
        box.style.display = box.style.display === "none" ? "" : "none";
      });
      d.querySelectorAll("[data-also]").forEach(
        (c) => c.addEventListener("click", () => {
          const day = Number(c.dataset.also);
          ed.before = ed.before || {};
          if (ed.also.has(day)) {
            if (ed.before[day]) ed.days[day] = ed.before[day];
            delete ed.before[day];
            ed.also.delete(day);
          } else {
            ed.before[day] = ed.days[day].map((x) => x.slice());
            ed.days[day] = ed.days[sd].map((x) => x.slice());
            ed.also.add(day);
          }
          ed.alsoFrom = sd;
          this._renderWide();
        })
      );
    },
    _minuteAt(bar, x) {
      const rect = bar.getBoundingClientRect();
      const w = rect.width || 1;
      return Math.max(0, Math.min(1439, (x - rect.left) / w * 1440));
    },
    // Move the selected block's start (edge 0) or end (edge 1), snapped. The
    // block keeps at least 15 minutes; a neighbour can shrink to nothing and is
    // then dropped, so a block can be dragged to 00:00 or 24:00.
    _shift(edge, delta, to = null) {
      const ed = this._ed;
      const [sd, si] = ed.sel;
      const bl = ed.days[sd];
      const b = bl[si];
      if (edge === 0 && si > 0) {
        const v = Math.min(Math.max(to === null ? b[0] + delta : to, bl[si - 1][0]), b[1] - SNAP);
        b[0] = v;
        bl[si - 1][1] = v;
      }
      if (edge === 1 && si < bl.length - 1) {
        const v = Math.min(Math.max(to === null ? b[1] + delta : to, b[0] + SNAP), bl[si + 1][1]);
        b[1] = v;
        bl[si + 1][0] = v;
      }
    },
    // A day's blocks with a white grip on every switch point; the selected
    // block outlined.
    _edBar(blocks, day) {
      const ed = this._ed;
      const sel = ed.sel[0] === day ? ed.sel[1] : -1;
      const bars = this._bars(blocks, ed.P).replace(
        /<b data-i="(\d+)"/g,
        (all, i) => Number(i) === sel ? `<b class="sel" data-i="${esc(i)}"` : all
      );
      const grips = blocks.slice(1).map(([a], k) => `<i class="g" data-k="${esc(k + 1)}" style="left:${a / 1440 * 100}%"></i>`).join("");
      return bars + grips;
    },
    // One pointer model for the week grid: press near a switch point drags it,
    // press on a block and move drags the block, press and release taps
    // (select, or split a block that is already selected). A palette preset
    // tapped first makes a tap add an hour of it.
    _barDown(ev, bar, day) {
      if (ev.button !== void 0 && ev.button > 0) return;
      const ed = this._ed;
      const perPx = 1440 / (bar.getBoundingClientRect().width || 1);
      const m0 = this._minuteAt(bar, ev.clientX);
      const start = ed.days[day].map((b) => b.slice());
      const k = nearestPoint(start, m0, 16 * perPx);
      const g = {
        bar,
        day,
        m0,
        start,
        k,
        i0: Math.max(
          0,
          start.findIndex(([a, e]) => a <= m0 && m0 < e)
        ),
        mode: ed.tool ? "tool" : k > 0 ? "point" : "block",
        x0: ev.clientX,
        y0: ev.clientY || 0,
        all: ed.days.map((bl) => bl.map((b) => b.slice())),
        lanes: this._dlg ? [...this._dlg.querySelectorAll(".bar.ed")] : [bar],
        moved: false
      };
      if (ev.preventDefault) ev.preventDefault();
      capturePointer(bar, ev);
      const move = (e) => this._barMove(g, e);
      const up = (e) => {
        bar.removeEventListener("pointermove", move);
        bar.removeEventListener("pointerup", up);
        bar.removeEventListener("pointercancel", up);
        bar.classList.remove("dragging");
        if (!g.moved && e.type === "pointerup") this._barTap(day, m0, g.i0);
        else if (g.moved && g.mode === "tool") ed.tool = null;
        this._renderWide();
      };
      bar.addEventListener("pointermove", move);
      bar.addEventListener("pointerup", up);
      bar.addEventListener("pointercancel", up);
    },
    _barMove(g, e) {
      if (!g.moved && Math.abs(e.clientX - g.x0) < 6 && Math.abs((e.clientY || 0) - g.y0) < 6) return;
      g.moved = true;
      g.bar.classList.add("dragging");
      const m = this._minuteAt(g.bar, e.clientX);
      if (g.mode === "tool") this._dragPaint(g, m, e.clientY || 0);
      else if (g.mode === "point") this._dragPoint(g, m);
      else this._dragBlock(g, m);
    },
    // Paint the range under the pointer, on every day from the first to this one
    _dragPaint(g, m, y) {
      const ed = this._ed;
      const lo = snap(Math.min(g.m0, m));
      const hi = Math.max(lo + SNAP, snap(Math.max(g.m0, m)));
      const d1 = laneIndexAt(g.lanes, y, g.day);
      const [da, db] = [Math.min(g.day, d1), Math.max(g.day, d1)];
      g.all.forEach((bl, d) => {
        ed.days[d] = d >= da && d <= db ? paint(bl, lo, Math.min(hi, 1440), ed.tool) : bl.map((b) => b.slice());
        if (g.lanes[d] && d !== g.day) g.lanes[d].innerHTML = this._edBar(ed.days[d], d);
      });
      ed.sel = [
        g.day,
        Math.max(
          0,
          ed.days[g.day].findIndex(([a, x]) => a <= lo && lo < x)
        )
      ];
      this._dragShow(g, m < g.m0 || Math.abs(m - g.m0) < 1 ? lo : hi);
    },
    _dragPoint(g, m) {
      const v = snap(m);
      this._ed.days[g.day] = moveBoundary(g.start, g.k, v);
      this._dragShow(g, Math.min(Math.max(v, g.start[g.k - 1][0]), g.start[g.k][1]));
    },
    _dragBlock(g, m) {
      const ed = this._ed;
      const [a, e, p] = g.start[g.i0];
      const to = Math.min(Math.max(snap(a + (m - g.m0)), 0), 1440 - (e - a));
      ed.days[g.day] = moveBlock(g.start, g.i0, to);
      ed.sel = [
        g.day,
        Math.max(
          0,
          ed.days[g.day].findIndex(([x, y, q]) => x <= to && to < y && q === p)
        )
      ];
      this._dragShow(g, to);
    },
    // Redraw the dragged day with a bubble that shows the time.
    _dragShow(g, at) {
      g.bar.innerHTML = this._edBar(this._ed.days[g.day], g.day);
      const bubble = document.createElement("div");
      bubble.className = "bubble";
      bubble.style.left = `${at / 1440 * 100}%`;
      bubble.textContent = hm(at);
      g.bar.appendChild(bubble);
    },
    // A click that ends a preset drag is not a tap.
    _dragged() {
      return Date.now() - (this._dragEnd || 0) < 400;
    },
    // Drag a preset from the palette or the side panel onto a day: an hour of
    // it lands centred on the pointer, shown live while you drag. Dropped
    // outside the days, nothing changes.
    _presetDown(ev, el, preset) {
      if (ev.button !== void 0 && ev.button > 0) return;
      const ed = this._ed;
      if (!ed.P[preset]) return;
      const all = ed.days.map((bl) => bl.map((b) => b.slice()));
      const bars = [...this._dlg.querySelectorAll(".bar.ed")];
      const x0 = ev.clientX;
      const y0 = ev.clientY || 0;
      let moved = false;
      let ghost = null;
      let drop = null;
      capturePointer(el, ev);
      const barAt = (x, y) => bars.findIndex((b) => {
        const r = b.getBoundingClientRect();
        return x >= r.left - 8 && x <= r.left + r.width + 8 && y >= r.top - 3 && y <= r.top + r.height + 3;
      });
      const move = (e) => {
        const x = e.clientX;
        const y = e.clientY || 0;
        if (!moved && Math.abs(x - x0) < 6 && Math.abs(y - y0) < 6) return;
        if (!moved) {
          moved = true;
          ghost = document.createElement("div");
          ghost.className = "pghost";
          ghost.style.background = this._presetColor(ed.P, preset);
          ghost.style.color = preset === "off" ? "#c8c8c8" : "#1c1c1c";
          ghost.textContent = ed.P[preset].name;
          this._dlg.appendChild(ghost);
        }
        ghost.style.left = `${x}px`;
        ghost.style.top = `${y}px`;
        const d = barAt(x, y);
        const from = d < 0 ? 0 : Math.min(Math.max(snap(this._minuteAt(bars[d], x) - 30), 0), 1440 - 60);
        drop = d < 0 ? null : [d, from];
        bars.forEach((b, i) => {
          ed.days[i] = i === d ? paint(all[i], from, from + 60, preset) : all[i].map((q) => q.slice());
          b.innerHTML = this._edBar(ed.days[i], i);
        });
        if (d >= 0) {
          const bubble = document.createElement("div");
          bubble.className = "bubble";
          bubble.style.left = `${from / 1440 * 100}%`;
          bubble.textContent = tr("{from} to {to}", { from: hm(from), to: hm(from + 60) });
          bars[d].appendChild(bubble);
        }
      };
      const up = (e) => {
        el.removeEventListener("pointermove", move);
        el.removeEventListener("pointerup", up);
        el.removeEventListener("pointercancel", up);
        if (ghost) ghost.remove();
        if (!moved) return;
        this._dragEnd = Date.now();
        if (e.type === "pointercancel" || !drop) ed.days = all;
        else
          ed.sel = [
            drop[0],
            Math.max(
              0,
              ed.days[drop[0]].findIndex(([a, x]) => a <= drop[1] && drop[1] < x)
            )
          ];
        ed.tool = null;
        this._renderWide();
      };
      el.addEventListener("pointermove", move);
      el.addEventListener("pointerup", up);
      el.addEventListener("pointercancel", up);
    },
    // Drag a day's name onto other days: every day passed gets a copy.
    _dayDown(ev, lab, day) {
      if (ev.button !== void 0 && ev.button > 0) return;
      const ed = this._ed;
      const all = ed.days.map((bl) => bl.map((b) => b.slice()));
      const lanes = [...this._dlg.querySelectorAll(".lane")];
      const y0 = ev.clientY || 0;
      let moved = false;
      if (ev.preventDefault) ev.preventDefault();
      capturePointer(lab, ev);
      const laneAt = (y) => laneIndexAt(lanes, y, day);
      const move = (e) => {
        if (!moved && Math.abs((e.clientY || 0) - y0) < 6) return;
        moved = true;
        const d1 = laneAt(e.clientY || 0);
        const [da, db] = [Math.min(day, d1), Math.max(day, d1)];
        lanes.forEach((l, d) => {
          const on = d !== day && d >= da && d <= db;
          ed.days[d] = on ? all[day].map((b) => b.slice()) : all[d].map((b) => b.slice());
          l.classList.toggle("copysrc", d === day);
          l.classList.toggle("copydst", on);
          const bar = l.querySelector(".bar");
          if (bar) bar.innerHTML = this._edBar(ed.days[d], d);
        });
      };
      const up = (e) => {
        lab.removeEventListener("pointermove", move);
        lab.removeEventListener("pointerup", up);
        lab.removeEventListener("pointercancel", up);
        if (!moved && e.type === "pointerup") ed.sel = [day, 0];
        if (e.type === "pointercancel") ed.days = all;
        this._renderWide();
      };
      lab.addEventListener("pointermove", move);
      lab.addEventListener("pointerup", up);
      lab.addEventListener("pointercancel", up);
    },
    _barTap(day, m, i) {
      const ed = this._ed;
      const blocks = ed.days[day];
      if (ed.tool) {
        const from = Math.min(snap(m), 1440 - 60);
        ed.days[day] = paint(blocks, from, from + 60, ed.tool);
        ed.sel = [day, ed.days[day].findIndex(([a, e]) => a <= from && from < e)];
        ed.tool = null;
      } else if (ed.sel[0] === day && ed.sel[1] === i) {
        const p = blocks[i][2];
        const other = Object.keys(ed.P).filter((x) => x !== "off").find((x) => x !== p) || "off";
        ed.days[day] = splitAt(blocks, i, m, other);
        const at = Math.min(blocks[i][1] - SNAP, Math.max(blocks[i][0] + SNAP, snap(m)));
        ed.sel = [
          day,
          Math.max(
            0,
            ed.days[day].findIndex(([a, e]) => a <= at && at < e)
          )
        ];
      } else {
        ed.sel = [day, i];
      }
    }
  };

  // src/schedule-editor.js
  var ScheduleEditorMixin = {
    // --------------------------------------------------------------- editor
    // Wide screens: the week as a grid (drag, palette, side panel). Phones and
    // narrow cards: one day as a list of switch points with time fields.
    // A room without a week (no schedule yet, or scheduling off from the start)
    // opens on the default week, unsaved; Save turns its schedule on.
    _editor(entityId, day = null) {
      const s = this._state(entityId);
      if (!editable(s)) return;
      const a = s.attributes;
      const r = this._rows.get(entityId);
      const label = r ? r.room.label : this._roomLabel(entityId);
      const fresh = !Array.isArray(a.schedule);
      const days = weekBlocks(fresh ? defaultWeek() : a.schedule);
      const wide = (window.innerWidth || 1024) >= 900;
      const first = day ?? ((/* @__PURE__ */ new Date()).getDay() + 6) % 7;
      this._ed = {
        entity: entityId,
        label,
        days,
        orig: fresh ? "" : JSON.stringify(toWeek(days)),
        P: presetMap(a),
        sel: [first, 0],
        tool: null,
        day: first,
        also: /* @__PURE__ */ new Set(),
        wide,
        switchTo: null,
        closing: false,
        fresh,
        wasOff: a.schedule_state === "off",
        empty: fresh || ["off", "none"].includes(a.schedule_state)
      };
      this._renderEd();
    },
    _renderEd() {
      if (this._ed.empty) this._renderEmpty();
      else if (this._ed.wide) this._renderWide();
      else this._renderList();
    },
    // Undo and redo: every render that changed the week is one step,
    // so a whole drag is one step. Only the week, not the selection.
    _record() {
      const ed = this._ed;
      const now = JSON.stringify(ed.days);
      if (!ed.hist) {
        ed.hist = [now];
        ed.hpos = 0;
        return;
      }
      if (ed.hist[ed.hpos] === now) return;
      ed.hist = ed.hist.slice(0, ed.hpos + 1);
      ed.hist.push(now);
      if (ed.hist.length > 100) ed.hist.shift();
      ed.hpos = ed.hist.length - 1;
    },
    _undo(step) {
      const ed = this._ed;
      const to = ed.hpos + step;
      if (!ed.hist || to < 0 || to >= ed.hist.length) return;
      ed.hpos = to;
      ed.days = JSON.parse(ed.hist[to]);
      ed.also = /* @__PURE__ */ new Set();
      ed.before = {};
      this._renderEd();
    },
    _undoHtml() {
      const ed = this._ed;
      return `<button class="btn undo" style="flex:none" aria-label="${esc(tr("Undo (Ctrl+Z)"))}"${ed.hpos > 0 ? "" : " disabled"}><ha-icon icon="mdi:undo"></ha-icon> ${esc(tr("Undo"))}</button><button class="btn redo" style="flex:none" aria-label="${esc(tr("Redo (Ctrl+Y)"))}"${ed.hist && ed.hpos < ed.hist.length - 1 ? "" : " disabled"}><ha-icon icon="mdi:redo"></ha-icon> ${esc(tr("Redo"))}</button>`;
    },
    _wireUndo(d) {
      d.querySelector(".undo").addEventListener("click", () => this._undo(-1));
      d.querySelector(".redo").addEventListener("click", () => this._undo(1));
      d.addEventListener("keydown", (ev) => {
        if (!(ev.ctrlKey || ev.metaKey) || ev.target.tagName === "INPUT") return;
        const k = ev.key.toLowerCase();
        if (k === "z" && !ev.shiftKey) {
          ev.preventDefault();
          this._undo(-1);
        } else if (k === "y" || k === "z" && ev.shiftKey) {
          ev.preventDefault();
          this._undo(1);
        }
      });
    },
    // A room without a schedule (none yet, or scheduling off) shows none: no
    // grid until you choose to make one, so a default week is never mistaken
    // for the room's schedule.
    _renderEmpty() {
      const ed = this._ed;
      const kept = !ed.fresh;
      const html = `${this._head(tr("Edit schedule"), ed.label)}
      <div>${this._roomChipsHtml()}</div>
      <div class="panel" style="align-items:flex-start">
        <div class="dtitle" style="font-size:16px">${esc(tr("{room} has no schedule", { room: ed.label }))}</div>
        <div class="hint">${esc(kept ? tr("Scheduling is off: the room keeps the temperature you set. Its last week is kept; turn scheduling on with it, or start over from the default week.") : tr("The room keeps the temperature you set. Make a schedule to start from the default week (Warm 07:00 to 22:00, Eco the rest of the day)."))} ${esc(tr("Nothing changes until you save."))}</div>
        <div class="dbtns" style="flex-wrap:wrap">${kept ? `<button class="btn primary mklast">${esc(tr("Use its last week"))}</button><button class="btn mkdef">${esc(tr("Start from the default week"))}</button>` : `<button class="btn primary mkdef">${esc(tr("Make schedule"))}</button>`}</div>
      </div>
      <div class="dbtns"><button class="btn cancel">${esc(tr("Close"))}</button></div>`;
      this._openDialog(html, (d) => {
        if (ed.wide) d.querySelector(".dbox").classList.add("wide");
        this._wireRoomChips(d);
        const open = (week) => {
          ed.days = weekBlocks(week);
          ed.empty = false;
          this._renderEd();
        };
        const last = d.querySelector(".mklast");
        if (last) last.addEventListener("click", () => open(this._state(ed.entity).attributes.schedule));
        d.querySelector(".mkdef").addEventListener("click", () => {
          if (kept) ed.orig = "";
          open(defaultWeek());
        });
        d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
      });
    },
    // Rooms the editor can switch to: the ones with a schedule.
    // Every room of the integration, also with scheduling off or no schedule
    // yet, and also the ones a `thermostats` list leaves out.
    _edRooms() {
      return this._houseRooms(this._rooms()).filter((r) => {
        const t = this._state(r.entity);
        return t && t.attributes.schedule_state !== void 0 && t.attributes.schedule_state !== "blocked";
      });
    },
    // A room shown without a schedule has no grid, so nothing to lose
    _edDirty() {
      if (this._ed.empty) return false;
      return JSON.stringify(toWeek(this._ed.days)) !== this._ed.orig;
    },
    // Closing by a tap beside the window, ✕ or Escape: ask first with unsaved changes. Cancel doesn't.
    _askClose() {
      if (!this._edDirty()) return this._closeDialog();
      this._ed.closing = true;
      this._ed.switchTo = null;
      this._renderEd();
    },
    // Presets opens over the editor and comes back to it, unsaved changes and all
    _editorPresets() {
      const ed = this._ed;
      this._presetsDialog((saved) => {
        this._ed = ed;
        if (saved) this._usePresets(saved);
        this._renderEd();
      });
    },
    // The presets just saved, without waiting for Home Assistant to report them. A removed preset
    // can only be in unsaved blocks (the integration refuses otherwise): those become Eco.
    _usePresets({ presets, temperatures }) {
      const ed = this._ed;
      const mine = temperatures[ed.entity] || {};
      const P = presetMap({ presets: presets.map((p) => ({ ...p, temperature: mine[p.id] ?? null })) });
      if (Object.keys(ed.P).some((id) => !P[id])) {
        ed.days = ed.days.map((blocks) => merge(blocks.map((b) => P[b[2]] ? b : [b[0], b[1], "eco"])));
        ed.hist = null;
        ed.also = /* @__PURE__ */ new Set();
        ed.before = {};
        if (!P[ed.tool]) ed.tool = null;
      }
      ed.P = P;
    },
    _roomChipsHtml() {
      const ed = this._ed;
      const rooms = this._edRooms();
      const why = (id) => {
        const at = this._state(id).attributes;
        const st = at.schedule_state;
        const along3 = at.drives_heat_source === false ? ` · ${tr("heats along only")}` : "";
        return (st === "off" ? ` · ${tr("scheduling off")}` : st === "none" ? ` · ${tr("no schedule")}` : "") + along3;
      };
      const cur = this._state(ed.entity);
      const along2 = cur && cur.attributes.drives_heat_source === false ? `<div class="hint along" style="margin-top:6px"><ha-icon icon="mdi:radiator" style="--mdc-icon-size:14px;vertical-align:-2px"></ha-icon> ${esc(tr(ALONG_TEXT))}</div>` : "";
      const note = along2 + (ed.fresh ? `<div class="hint" style="margin-top:6px">${esc(tr("{room} has no schedule yet: this is the default week. Save starts it.", { room: ed.label }))}</div>` : ed.wasOff ? `<div class="hint" style="margin-top:6px">${esc(tr("Scheduling is off for {room}: Save turns it on with this week.", { room: ed.label }))}</div>` : "");
      const ask = ed.switchTo || ed.closing ? `<div class="warnline" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:6px">${esc(tr("Unsaved changes in {room}.", { room: ed.label }))}
        <button class="btn primary swsave" style="flex:none">${esc(ed.closing ? tr("Save and close") : tr("Save and switch"))}</button><button class="btn swdrop" style="flex:none">${esc(tr("Discard"))}</button><button class="btn swstay" style="flex:none">${esc(tr("Stay"))}</button></div>` : "";
      const pick2 = rooms.length < 2 ? "" : `<select class="edroom" aria-label="${esc(tr("Room"))}">${rooms.map((r) => `<option value="${esc(r.entity)}"${r.entity === ed.entity ? " selected" : ""}>${esc(r.label)}${why(r.entity)}</option>`).join("")}</select>`;
      return `${pick2}${ask}${note}`;
    },
    _wireRoomChips(d) {
      const ed = this._ed;
      const go = () => ed.closing ? this._closeDialog() : this._editor(ed.switchTo, ed.wide ? ed.sel[0] : ed.day);
      this._dismiss = () => this._askClose();
      const pick2 = d.querySelector(".edroom");
      if (pick2)
        pick2.addEventListener("change", () => {
          const id = pick2.value;
          if (id === ed.entity) return;
          ed.switchTo = id;
          ed.closing = false;
          if (this._edDirty()) this._renderEd();
          else go();
        });
      const save = d.querySelector(".swsave");
      if (save)
        save.addEventListener("click", async () => {
          if (this._tooMany()) return;
          const ok = await this._call(INTEGRATION, "set_schedule", { entity_id: ed.entity, week: toWeek(ed.days) });
          if (ok) go();
        });
      const drop = d.querySelector(".swdrop");
      if (drop) drop.addEventListener("click", go);
      const stay = d.querySelector(".swstay");
      if (stay)
        stay.addEventListener("click", () => {
          ed.switchTo = null;
          ed.closing = false;
          this._renderEd();
        });
    },
    // Merge the selected day and keep the selection on the same block, after a
    // drag or step that may have shrunk a neighbour to nothing.
    _normalizeSel() {
      const ed = this._ed;
      const [sd, si] = ed.sel;
      const b = ed.days[sd][si];
      const mid = b ? (b[0] + b[1]) / 2 : 0;
      ed.days[sd] = merge(ed.days[sd]);
      ed.sel = [
        sd,
        Math.max(
          0,
          ed.days[sd].findIndex(([a, e]) => a <= mid && mid < e)
        )
      ];
    },
    _choicesHtml(current) {
      const P = this._ed.P;
      return Object.entries(P).filter(([id]) => id !== "off").concat([["off", P.off]]).map(([id, p]) => {
        const notUsed = id !== "off" && p.temperature === null;
        const t = id === "off" ? tr("Off") : notUsed ? tr("not used · Off") : `${fmt(p.temperature)}°`;
        const bg = id === current ? `background:${esc(this._presetColor(P, id))};color:${id === "off" ? "#c8c8c8" : "#1c1c1c"}` : "";
        return `<button class="choice" data-p="${esc(id)}" style="${esc(bg)}">${esc(p.name)}<small>${esc(t)}</small></button>`;
      }).join("");
    },
    _tooMany() {
      const bad = this._ed.days.map((b, d) => merge(b).length > MAX_POINTS ? dayNames()[d] : null).filter(Boolean);
      return bad.length ? tr("At most {max} switch points per day: {days}", { max: MAX_POINTS, days: bad.join(", ") }) : "";
    },
    _renderWide() {
      const ed = this._ed;
      this._normalizeSel();
      this._record();
      if (ed.alsoFrom !== void 0 && ed.alsoFrom !== ed.sel[0]) {
        ed.also = /* @__PURE__ */ new Set();
        ed.before = {};
        ed.alsoFrom = void 0;
      }
      const [sd, si] = ed.sel;
      const palette = Object.keys(ed.P).filter((k) => k !== "off").concat(["off"]);
      const html = `${this._head(tr("Edit schedule"), ed.label)}
      <div style="display:flex;gap:10px;align-items:flex-start;margin-top:-6px"><div style="flex:1">${this._roomChipsHtml()}</div>${this._undoHtml()}<button class="btn openpresets" style="flex:none">${esc(tr("Presets"))}</button></div>
      <div class="edgrid">
        ${this._wideWeekHtml(palette)}
        ${this._widePanelHtml(sd, si)}
      </div>`;
      const keepCopy = this._dlg && this._dlg.querySelector(".copyto") && this._dlg.querySelector(".copyto").style.display !== "none";
      this._openDialog(html, (d) => {
        d.querySelector(".dbox").classList.add("wide");
        if (keepCopy) d.querySelector(".copyto").style.display = "";
        this._wireWideDrag(d);
        this._wireWideBlock(d, sd, si, palette);
        this._wireCopyDay(d, sd);
        this._wireRoomChips(d);
        d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
        d.querySelector(".save").addEventListener("click", () => this._saveWeek());
        d.querySelector(".openpresets").addEventListener("click", () => this._editorPresets());
        this._wireUndo(d);
      });
    },
    // The palette and the week's lanes.
    _wideWeekHtml(palette) {
      const ed = this._ed;
      const P = ed.P;
      const hint = ed.tool ? tr("Painting {preset}: drag over a day, or down over more days", { preset: P[ed.tool].name }) : tr("Drag a preset onto a day, or tap it and drag over the days");
      return `<div>
          <div class="chips" style="margin-bottom:10px"><span class="hint" style="align-self:center">${esc(hint)}</span>
            ${palette.map((k) => `<button class="chip${ed.tool === k ? " pick" : ""}" data-tool="${esc(k)}" aria-pressed="${ed.tool === k}"><i style="display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;background:${esc(this._presetColor(P, k))}"></i>${esc(P[k].name)}</button>`).join("")}</div>
          <div class="ticks"><span>00</span><span>03</span><span>06</span><span>09</span><span>12</span><span>15</span><span>18</span><span>21</span><span>24</span></div>
          <div class="lanes">${ed.days.map((blocks, d) => `<div class="lane" data-d="${esc(d)}"><span class="dl" data-d="${esc(d)}" title="${esc(tr("Drag onto other days to copy"))}">${esc(dayNames()[d])}</span><div class="bar ed" data-d="${esc(d)}">${this._edBar(blocks, d)}</div></div>`).join("")}</div>
          <div class="hint" style="margin-top:8px">${esc(tr("Drag a white switch point to change its time, or drag a block to move it. Tap a block to select it; tap it again to split it there. Drag a day's name onto other days to copy it. Everything snaps to 15 minutes."))}</div>
        </div>`;
    },
    // The side panel of the selected block.
    _widePanelHtml(sd, si) {
      const ed = this._ed;
      const day = ed.days[sd];
      const b = day[si] || day[0];
      const tooMany = this._tooMany();
      return `<div class="panel">
          <div class="dsub">${esc(tr("Selected block"))}</div>
          <div class="dtitle" style="font-size:16px">${esc(dayNames()[sd])} · ${esc(tr("{from} to {to}", { from: hm(b[0]), to: hm(b[1]) }))}</div>
          ${blockTimesHtml(b, si === 0, si === day.length - 1, day.length === 1)}
          <div class="choices">${this._choicesHtml(b[2])}</div>
          ${byHtml(b)}
          <div class="dbtns"><button class="btn split"${b[1] - b[0] < 2 * SNAP ? " disabled" : ""}>${esc(tr("Split block"))}</button><button class="btn rmblock"${day.length < 2 ? " disabled" : ""}>${esc(tr("Remove block"))}</button></div>
          <div class="dbtns"><button class="btn copyday">${esc(tr("Copy day to…"))}</button></div>
          <div class="chips copyto" style="display:none">${dayNames().map(
        (n, d) => d === sd ? "" : `<button class="chip${ed.also.has(d) ? " pick" : ""}" data-also="${esc(d)}">${esc(n)}</button>`
      ).join("")}</div>
          ${tooMany ? `<div class="warnline">${esc(tooMany)}</div>` : ""}
          <div class="dbtns" style="margin-top:auto"><button class="btn cancel">${esc(tr("Cancel"))}</button><button class="btn primary save"${tooMany ? " disabled" : ""}>${esc(tr("Save"))}</button></div>
        </div>`;
    }
  };

  // src/schedule-list.js
  var ScheduleListMixin = {
    // Phone: one day as a list of switch points.
    _renderList() {
      const ed = this._ed;
      this._record();
      const day = ed.day;
      const P = ed.P;
      const blocks = ed.days[day];
      const options = Object.keys(P).filter((k) => k !== "off").concat(["off"]);
      const tooMany = this._tooMany();
      const html = `${this._head(ed.label, daysFull()[day])}
      <div style="display:flex;gap:8px;align-items:flex-start;flex-wrap:wrap"><div style="flex:1">${this._roomChipsHtml()}</div>${this._undoHtml()}</div>
      <div class="chips">${dayNames().map((n, d) => `<button class="chip${d === day ? " on" : ""}" data-day="${esc(d)}">${esc(n)}</button>`).join("")}</div>
      <div><div class="bar" style="height:22px;cursor:default">${this._bars(blocks, P, false)}</div>
        <div class="ticks" style="margin-left:0"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div></div>
      <fieldset><legend>${esc(tr("Switch points"))}</legend><div class="pts">
        ${listPointsHtml(blocks, options, P)}
      </div><button class="btn addpt" style="margin-top:6px">${esc(tr("+ Add switch point"))}</button></fieldset>
      <fieldset><legend>${esc(tr("Also use for"))}</legend><div class="chips">${dayNames().map(
        (n, d) => d === day ? "" : `<button class="chip${ed.also.has(d) ? " pick" : ""}" data-also="${esc(d)}">${esc(n)}</button>`
      ).join("")}</div></fieldset>
      ${tooMany ? `<div class="warnline">${esc(tooMany)}</div>` : ""}
      <div class="dbtns"><button class="btn cancel">${esc(tr("Cancel"))}</button><button class="btn primary save"${tooMany ? " disabled" : ""}>${esc(tr("Save"))}${ed.also.size ? ` ${[day, ...ed.also].sort().map((d) => dayNames()[d]).join(" + ")}` : ""}</button></div>`;
      this._openDialog(html, (d) => {
        const copyAlso = () => this._copyAlso(day);
        this._wireUndo(d);
        this._wireRoomChips(d);
        d.querySelectorAll("[data-day]").forEach(
          (c) => c.addEventListener("click", () => {
            copyAlso();
            ed.day = Number(c.dataset.day);
            ed.also = /* @__PURE__ */ new Set();
            this._renderList();
          })
        );
        this._wireListPoints(d, day, options, copyAlso);
        d.querySelectorAll("[data-also]").forEach(
          (c) => c.addEventListener("click", () => {
            const o = Number(c.dataset.also);
            if (ed.also.has(o)) ed.also.delete(o);
            else ed.also.add(o);
            copyAlso();
            this._renderList();
          })
        );
        d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
        d.querySelector(".save").addEventListener("click", () => {
          copyAlso();
          this._saveWeek();
        });
      });
    },
    // The switch points of the day: preset, time, remove, add.
    _wireListPoints(d, day, options, copyAlso) {
      const ed = this._ed;
      d.querySelectorAll(".pt").forEach((row) => {
        const i = Number(row.dataset.i);
        row.querySelector("select").addEventListener("change", (ev) => {
          ed.days[day][i][2] = ev.target.value;
          if (ev.target.value === "off") ed.days[day][i].length = 3;
          ed.days[day] = merge(ed.days[day]);
          copyAlso();
          this._renderList();
        });
        row.querySelector(".bychk").addEventListener("change", (ev) => {
          setBy(ed.days[day][i], ev.target.checked);
          copyAlso();
          this._renderList();
        });
        row.querySelector("input[type=time]").addEventListener("change", (ev) => {
          const m = snap(minutes(ev.target.value || "00:00"));
          const bl = ed.days[day];
          const lo = bl[i - 1][0] + SNAP;
          const hi = i + 1 < bl.length ? bl[i + 1][0] - SNAP : 1440 - SNAP;
          const v = Math.min(Math.max(m, lo), hi);
          bl[i][0] = v;
          bl[i - 1][1] = v;
          copyAlso();
          this._renderList();
        });
        row.querySelector(".rm").addEventListener("click", () => {
          const bl = ed.days[day];
          bl[i - 1][1] = bl[i][1];
          bl.splice(i, 1);
          ed.days[day] = merge(bl);
          copyAlso();
          this._renderList();
        });
      });
      d.querySelector(".addpt").addEventListener("click", () => {
        const bl = ed.days[day];
        const last = bl[bl.length - 1];
        const at = Math.min(1440 - SNAP, snap(last[0] + Math.max(SNAP, (last[1] - last[0]) / 2)));
        if (at > last[0]) {
          const other = options.find((k) => k !== last[2]) || last[2];
          ed.days[day] = paint(bl, at, last[1], other);
        }
        copyAlso();
        this._renderList();
      });
    },
    // "Also use for": the other days get a copy of this one.
    _copyAlso(day) {
      const ed = this._ed;
      ed.also.forEach((o) => {
        ed.days[o] = ed.days[day].map((x) => x.slice());
      });
    },
    async _saveWeek() {
      const ed = this._ed;
      if (this._tooMany()) return;
      const ok = await this._call(INTEGRATION, "set_schedule", { entity_id: ed.entity, week: toWeek(ed.days) });
      if (ok) this._closeDialog();
    },
    // Copy a room's week to other rooms; warn first about presets they don't use.
    _copyDialog(entityId) {
      const s = this._state(entityId);
      if (!s) return;
      const week = s.attributes.schedule;
      const P = presetMap(s.attributes);
      const usedIds = new Set(
        weekBlocks(week).flat().map((b) => b[2]).filter((p) => p !== "off")
      );
      const targets = this._houseRooms(this._rooms()).filter((r) => {
        const t = this._state(r.entity);
        return r.entity !== entityId && t && t.attributes.schedule_state !== void 0 && t.state !== "unavailable";
      });
      const picked = /* @__PURE__ */ new Set();
      const render = () => {
        const warn = [...picked].map((id) => {
          const tp = presetMap(this._state(id).attributes);
          const missing = [...usedIds].filter((p) => tp[p] && tp[p].temperature === null).map((p) => P[p] ? P[p].name : p);
          const name = targets.find((r) => r.entity === id).label;
          return missing.length ? tr("{room} doesn't use {presets}: that becomes Off there.", { room: name, presets: missing.join(", ") }) : null;
        }).filter(Boolean);
        const html = `${this._head(
          tr("Copy schedule"),
          tr("From {room} to", { room: (this._rows.get(entityId) || { room: { label: entityId } }).room.label })
        )}
        <div class="chips">${targets.map((r) => `<button class="chip${picked.has(r.entity) ? " pick" : ""}" data-e="${esc(r.entity)}">${esc(r.label)}</button>`).join("")}</div>
        ${warn.map((w) => `<div class="warnline">${esc(w)}</div>`).join("")}
        <div class="hint">${esc(tr("The rooms you pick get this week; their changes by hand end."))}</div>
        <div class="dbtns"><button class="btn cancel">${esc(tr("Cancel"))}</button><button class="btn primary go"${picked.size ? "" : " disabled"}>${esc(warn.length ? tr("Copy anyway") : tr("Copy"))}</button></div>`;
        this._openDialog(html, (d) => {
          d.querySelectorAll("[data-e]").forEach(
            (c) => c.addEventListener("click", () => {
              if (picked.has(c.dataset.e)) picked.delete(c.dataset.e);
              else picked.add(c.dataset.e);
              render();
            })
          );
          d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
          d.querySelector(".go").addEventListener("click", async () => {
            for (const id of picked) await this._call(INTEGRATION, "set_schedule", { entity_id: id, week });
            this._closeDialog();
          });
        });
      };
      render();
    }
  };

  // src/shadow.js
  var ShadowMixin = {
    // ------------------------------------------------------- learning view
    // The integration's learning entities by LEARN_KEYS name (none without the learning features).
    // The Shadow report sensor: only there in shadow mode (#282).
    _shadowEntity() {
      const ents = this._hass.entities || {};
      return Object.keys(ents).find(
        (k) => ents[k].platform === INTEGRATION && ents[k].translation_key === "shadow_report" && this._state(k)
      ) || null;
    },
    _updateShadowNote(entityId) {
      const s = entityId && this._state(entityId);
      const e = this._el;
      e.shadown.classList.toggle("show", !!s);
      e.shadownText.textContent = s ? tr("Shadow mode, day {day} of your trial: nothing is controlled. Tap for the report.", { day: s.state }) : "";
    },
    _renderShadow(entityId) {
      const s = this._state(entityId);
      const key = JSON.stringify(s && [s.state, s.attributes]);
      if (key === this._shadowKey) return;
      this._shadowKey = key;
      this._el.shadowv.innerHTML = this._shadowReport(s.attributes);
      this._el.shadowv.querySelectorAll("[data-e]").forEach((el) => el.addEventListener("click", () => this._moreInfo(el.dataset.e)));
    },
    // Minutes as "1 h 05 min".
    _dur(m) {
      const v = Math.round(num(m) || 0);
      return v >= 60 ? tr("{h} h {m} min", { h: Math.floor(v / 60), m: pad(v % 60) }) : tr("{m} min", { m: v });
    },
    // A difference in minutes as "would start 40 min earlier".
    _diffText(m, verb) {
      if (m === null || m === void 0) return null;
      const t = this._dur(Math.abs(m));
      if (m === 0) return verb === "start" ? tr("would start at the same time") : tr("would stop at the same time");
      if (verb === "start") return m < 0 ? tr("would start {t} earlier", { t }) : tr("would start {t} later", { t });
      return m < 0 ? tr("would stop {t} earlier", { t }) : tr("would stop {t} later", { t });
    },
    _whenRange(f) {
      const d = new Date(f.start);
      const day = isNaN(d.getTime()) ? "" : d.toLocaleDateString(dateLocale(), { weekday: "short", day: "numeric", month: "short" });
      return `${day} ${tr("{from} to {to}", { from: f.start.slice(11, 16), to: f.end.slice(11, 16) })}`;
    },
    _shadowRoom(r) {
      const measured = [];
      if (r.miss_min) measured.push(tr("{t} below target", { t: this._dur(r.miss_min) }));
      if (r.over_min)
        measured.push(tr("{t} over target, up to {max}°", { t: this._dur(r.over_min), max: fmt(r.over_max) }));
      if (r.off_heat_min) measured.push(tr("{t} heated while off", { t: this._dur(r.off_heat_min) }));
      const compared = r.trv_diff_min ? tr("TRV target different for {t}", { t: this._dur(r.trv_diff_min) }) : tr("TRV targets as it would set them");
      return `<div class="srow"><b>${esc(r.name)}</b><span>${esc(measured.join(" · ") || tr("No comfort misses or overshoot"))}<small>${esc(compared)}</small></span></div>`;
    },
    _shadowHouse(house, from, estimates) {
      if (!from)
        return `<div class="srow"><b>${esc(tr("House"))}</b><span>${esc(tr("No sensor says when your heating is on, so only room temperatures are compared."))}<small>${esc(tr("Add a flame or CH active sensor on the learning page, or use a thermostat that reports when it heats."))}</small></span></div>`;
      const parts = [
        tr("Heating on {actual}, it would have asked for {shadow}", {
          actual: this._dur(house.actual_min),
          shadow: this._dur(house.shadow_min)
        })
      ];
      if (house.starts_per_hour !== null && house.starts_per_hour !== void 0)
        parts.push(tr("{n} burner starts, {rate} an hour", { n: house.starts, rate: fmt(house.starts_per_hour) }));
      const sub = [];
      if (house.closed_valves_min) sub.push(tr("{t} into closed valves", { t: this._dur(house.closed_valves_min) }));
      if (house.nobody_home_min) sub.push(tr("{t} with nobody home", { t: this._dur(house.nobody_home_min) }));
      const timing = [this._diffText(house.start_diff_min, "start"), this._diffText(house.stop_diff_min, "stop")].filter(
        Boolean
      );
      if (timing.length) sub.push(tr("On average it {timing}", { timing: timing.join(tr(" and ")) }));
      sub.push(this._shadowEstimate(house.estimate, estimates));
      return `<div class="srow"><b>${esc(tr("House"))}</b><span>${esc(parts.join(" · "))}${sub.length ? `<small>${esc(sub.join(" · "))}</small>` : ""}</span></div>`;
    },
    // Level 3, always called an estimate: only once gas per degree-day is proven.
    _shadowEstimate(est, ready) {
      if (!ready) return tr("Gas estimate once gas per degree-day is proven");
      if (!est) return tr("Gas estimate after an hour of heating with a gas meter");
      const d = num(est.difference_m3) || 0;
      const n = fmt(Math.abs(d));
      const what = d === 0 ? tr("the same gas") : d < 0 ? tr("{n} m³ less gas", { n }) : tr("{n} m³ more gas", { n });
      return tr("Estimate: about {what}, from your {rate} m³ per hour of heating", {
        what,
        rate: fmt(est.m3_per_hour, 2)
      });
    },
    // Today per quarter of an hour: what it would heat on top, what your heating heated below.
    _shadowToday(today, names) {
      const keys = Object.keys(today || {});
      if (!keys.length) return "";
      const order2 = ["_house", ...keys.filter((k) => k !== "_house")].filter((k) => today[k]);
      const row = (k) => {
        const cells = today[k].map(
          ([would, did], i) => [
            would ? `<rect class="sw" x="${esc(i)}" y="0" width="1" height="4" opacity="${fmt(Math.min(would / 15, 1), 2)}"/>` : "",
            did ? `<rect class="sd" x="${esc(i)}" y="5" width="1" height="4" opacity="${fmt(Math.min(did / 15, 1), 2)}"/>` : ""
          ].join("")
        ).join("");
        const name = k === "_house" ? tr("House") : names[k] || k;
        return `<div class="srow"><b>${esc(name)}</b><svg class="sstrip" viewBox="0 0 96 9" preserveAspectRatio="none">${cells}</svg></div>`;
      };
      return `<div class="lsec"><h4>${esc(tr("Today"))}</h4>${order2.map(row).join("")}<div class="srow"><b></b><small class="snote"><span class="skey sw"></span>${esc(tr("would heat"))} <span class="skey sd"></span>${esc(tr("your heating heated"))}</small></div></div>`;
    },
    _shadowWould(list) {
      const would = (list || []).slice(-8).reverse();
      if (!would.length) return `<div class="srow"><b></b><span>${esc(tr("Nothing yet"))}</span></div>`;
      return would.map(
        (x) => `<div class="srow" role="button" data-e="${esc(x.entity_id)}"><b>${esc(hhmm(x.at))}</b><span>${esc(x.entity_id)} · ${esc(String(x.value))}</span></div>`
      ).join("");
    },
    // Before Control: what is still missing, or ready (#312)
    _shadowReadiness(r) {
      if (!r) return "";
      const texts = {
        no_heating_sensor: trMark(
          "Nothing says when your heating is on: add a CH active or burner flame sensor on the learning page"
        ),
        learning_off: trMark("The learning features are off: switch them on, so warm-ups are learned")
      };
      if (r.ready) {
        return `<div class="lsec"><h4>${esc(tr("Ready for Control"))}</h4><div class="srow"><b></b><span>${esc(tr("Every room has learned its warm-up. Switch to Control in the Repairs of Home Assistant, or in the system's options."))}</span></div></div>`;
      }
      const rows = [
        ...(r.missing || []).map(
          (k) => `<div class="srow"><b></b><span>${esc(texts[k] ? tr(texts[k]) : k)}</span></div>`
        ),
        ...(r.rooms || []).map(
          (x) => `<div class="srow"><b>${esc(x.room)}</b><span>${esc(tr("{n} of {needed} warm-ups learned", { n: x.warm_ups, needed: r.needed }))}</span></div>`
        )
      ].join("");
      return `<div class="lsec"><h4>${esc(tr("Before Control"))}</h4>${rows}</div>`;
    },
    _shadowReport(a) {
      const week = a.week || { house: {}, rooms: {} };
      const house = week.house || {};
      const rooms = Object.values(week.rooms || {});
      const flags = (a.flags || []).slice(-5).reverse();
      const flagRows = flags.map(
        (f) => `<div class="srow"><b>${esc(this._whenRange(f))}</b><span>${esc(SHADOW_FLAGS[f.kind] ? tr(SHADOW_FLAGS[f.kind]) : f.kind)}</span></div>`
      ).join("");
      const wouldRows = this._shadowWould(a.would);
      const names = Object.fromEntries(Object.entries(week.rooms || {}).map(([k, r]) => [k, r.name]));
      return `
      <div class="lsec"><h4>${esc(trPlural(house.days || 0, "Last {n} day, measured", "Last {n} days, measured"))}</h4>
        ${this._shadowHouse(house, a.heating_from, a.estimates)}${rooms.map((r) => this._shadowRoom(r)).join("")}</div>
      ${this._shadowReadiness(a.readiness)}
      ${this._shadowToday(a.today, names)}
      ${flags.length ? `<div class="lsec"><h4>${esc(tr("Flags"))}</h4>${flagRows}</div>` : ""}
      <div class="lsec"><h4>${esc(tr("What it would have sent"))}</h4>${wouldRows}</div>
      <div class="lsec"><small class="snote">${esc(tr("Measured: what your current heating did. Nothing is sent while in shadow mode; switch to Control in the system's options."))}</small></div>`;
    }
  };

  // src/style.js
  var STYLE = `
  :host {
${Object.values(COLORS).map(([v, d]) => `    ${v}: ${d};`).join("\n")}
    --hc-soft: var(--secondary-background-color, rgba(127,127,127,.15));
  }
  ha-card { container-type: inline-size; padding: 12px; box-sizing: border-box; display: flex; flex-direction: column; gap: 10px; }
  button {
    border: none; font: inherit; cursor: pointer; padding: 0;
    display: flex; align-items: center; justify-content: center;
    -webkit-tap-highlight-color: transparent;
  }
  button:disabled { opacity: .35; cursor: default; }

  /* Header */
  .head { display: flex; align-items: center; gap: 10px; }
  .icon {
    width: 44px; height: 44px; border-radius: 50%; flex: none;
    color: var(--hc-idle); background: color-mix(in srgb, var(--hc-idle) 15%, transparent);
    transition: background .3s, color .3s; position: relative;
  }
  .pumping .head .icon { color: var(--hc-pump); background: color-mix(in srgb, var(--hc-pump) 15%, transparent); }
  .dhw .head .icon { color: var(--hc-dhw); background: color-mix(in srgb, var(--hc-dhw) 15%, transparent); }
  .coldwater .head .icon { color: var(--hc-water); background: color-mix(in srgb, var(--hc-water) 15%, transparent); }
  /* Cold water: hide the icon's own drop and let a drop fall from the spout. */
  #drip {
    display: none; position: absolute; left: 27px; top: 23px; width: 4px; height: 4px; pointer-events: none;
    background: currentColor; border-radius: 0 50% 50% 50%; transform: rotate(45deg);
  }
  .coldwater #flame { clip-path: polygon(0 0, 100% 0, 100% 58%, 66% 58%, 66% 100%, 0 100%); }
  .coldwater #drip { display: block; animation: drop 1.1s ease-in infinite; }
  .burning .head .icon { color: var(--hc-fire); background: color-mix(in srgb, var(--hc-fire) 20%, transparent); }
  .alert .head .icon { color: var(--hc-warn); background: color-mix(in srgb, var(--hc-warn) 20%, transparent); }
  .offline .head .icon { color: var(--hc-offline); background: color-mix(in srgb, var(--hc-offline) 15%, transparent); }
  /* Animations run only while the header shows the flame or shower head:
     fault and pressure warnings keep their own static icon. Offline never
     sets burning or dhw. */
  .burning:not(.fault):not(.alert) #flame { animation: flicker 1.6s ease-in-out infinite; transform-origin: 50% 90%; }
  .dhw:not(.fault):not(.alert) #flame { animation: shower 0.7s ease-out infinite; }
  .htext { flex: 1; min-width: 0; cursor: pointer; }
  .title { font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); }
  .winner { font-size: 18px; font-weight: 600; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .burning .winner { color: var(--hc-fire); }
  .sub { font-size: 12px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .note { display: none; align-items: center; gap: 6px; cursor: pointer; font-size: 12px; padding: 6px 8px; border-radius: 8px; }
  .note ha-icon { --mdc-icon-size: 16px; flex: none; }
  .note.show { display: flex; }
  #warn { color: var(--hc-warn); background: color-mix(in srgb, var(--hc-warn) 12%, transparent); }
  #fault {
    display: none; align-items: center; gap: 10px; cursor: pointer;
    padding: 10px 12px; border-radius: 10px; color: #fff; background: var(--hc-err);
    font-size: 14px; font-weight: 600; animation: pulse 2s ease-in-out infinite;
  }
  #fault ha-icon { --mdc-icon-size: 26px; flex: none; }
  #fault small { display: block; font-size: 12px; font-weight: 400; opacity: .9; }
  .fault #fault { display: flex; }
  ha-card.fault { border: 2px solid var(--hc-err); }
  .fault .head .icon { color: var(--hc-err); background: color-mix(in srgb, var(--hc-err) 20%, transparent); }
  .fault .winner { color: var(--hc-err); }
  #sched { color: var(--secondary-text-color); background: var(--hc-soft); }

  /* Water flow under the status line while a room wins (or a fault shows). */
  .flowline { display: none; align-items: center; gap: 3px; font-size: 12px; font-weight: 500; color: var(--hc-water); white-space: nowrap; }
  .flowline.show { display: flex; }
  .flowline.hot { color: var(--hc-dhw); }
  .flowline ha-icon { --mdc-icon-size: 14px; flex: none; }
  .flowline.show #drop { animation: drip 1.4s ease-in infinite; }
  .flowhead .winner { color: var(--hc-water); }
  .flowhead.dhw .winner { color: var(--hc-dhw); }

  /* Header pills: schedule / suspended, guest mode */
  .pills { display: flex; gap: 6px; flex-wrap: wrap; }
  .pill { height: 32px; padding: 0 12px; border-radius: 16px; gap: 6px; font-size: 12px; font-weight: 500; background: var(--hc-soft); color: var(--primary-text-color); }
  .pill ha-icon { --mdc-icon-size: 16px; color: var(--hc-accent); }
  .pill.on { background: color-mix(in srgb, var(--hc-accent) 18%, transparent); }
  .pill.susp { background: color-mix(in srgb, ${SUN} 15%, transparent); color: ${SUN}; font-weight: 600; }
  .pill.susp ha-icon { color: ${SUN}; }
  #nosched { color: ${SUN}; background: color-mix(in srgb, ${SUN} 12%, transparent); }

  /* Rooms */
  .rooms { display: flex; flex-direction: column; gap: 4px; }
  .row { padding: 6px 6px 7px 10px; border-radius: 12px; border: 1px solid transparent; }
  .rgrid { display: grid; grid-template-columns: minmax(0,3fr) minmax(56px,2fr) auto 34px; align-items: center; gap: 8px; }
  .rsched { font-size: 11px; color: var(--secondary-text-color); display: none; align-items: center; gap: 3px; white-space: nowrap; overflow: hidden; }
  .rsched.show { display: flex; }
  .rsched ha-icon { --mdc-icon-size: 12px; flex: none; }
  .rsched span { overflow: hidden; text-overflow: ellipsis; }
  .rsched.manual { color: var(--hc-override); font-weight: 500; }
  .rsched.sun, .rsched.none, .rsched.susp { color: ${SUN}; }
  .rsched.none { font-weight: 600; }
  .rsched.mine { font-style: italic; }
  .strip { position: relative; height: 4px; margin-top: 7px; border-radius: 2px; background: var(--hc-soft); overflow: hidden; display: none; }
  .strip.show { display: block; }
  .strip i { position: absolute; top: 0; bottom: 0; }
  .strip i.over { background: repeating-linear-gradient(135deg, var(--hc-override) 0 4px, transparent 4px 8px); }
  .strip i.sunwait { background: repeating-linear-gradient(135deg, ${SUN} 0 4px, transparent 4px 8px); }
  .strip i.now { width: 2px; background: var(--primary-text-color); }
  .rtgt.tap { cursor: pointer; border-radius: 6px; }
  .rtgt.tap:hover { background: var(--hc-soft); }
  .row.manual .rtgt { color: var(--hc-override); }
  /* No schedule: hatched, holds the temperature without schedule, two ways out */
  .row.nosched { border: 1px dashed color-mix(in srgb, ${SUN} 50%, transparent); background: repeating-linear-gradient(135deg, color-mix(in srgb, ${SUN} 6%, transparent) 0 8px, transparent 8px 16px); }
  .row.nosched .rtgt { opacity: .55; }
  .nsbox { display: none; margin-top: 8px; }
  .row.nosched .nsbox { display: block; }
  .nsbox p { margin: 0 0 8px; font-size: 11px; color: var(--secondary-text-color); line-height: 1.4; }
  .nsbtns { display: flex; gap: 8px; }
  .btn { flex: 1; min-height: 40px; border-radius: 10px; font-size: 13px; font-weight: 600; background: var(--hc-soft); color: var(--primary-text-color); padding: 0 12px; }
  .btn.primary { background: var(--hc-accent); color: #1c1c1c; font-weight: 700; }

  /* Views */
  .tabs { display: flex; gap: 4px; background: var(--hc-soft); border-radius: 10px; padding: 3px; }
  .tab { flex: 1; height: 34px; border-radius: 8px; background: transparent; color: var(--secondary-text-color); font-size: 13px; font-weight: 500; }
  .tab.on { background: color-mix(in srgb, var(--primary-text-color) 14%, transparent); color: var(--primary-text-color); font-weight: 600; }
  .rsched { cursor: pointer; }
  .chips { display: flex; gap: 6px; flex-wrap: wrap; }
  .chip { min-height: 34px; padding: 0 12px; border-radius: 17px; font-size: 12px; font-weight: 500; background: var(--hc-soft); color: var(--primary-text-color); border: 1px solid transparent; }
  .chip.on { background: var(--hc-accent); color: #1c1c1c; font-weight: 600; }
  .chip.pick { border-color: var(--hc-accent); background: color-mix(in srgb, var(--hc-accent) 14%, transparent); }
  .legend { display: flex; gap: 10px; flex-wrap: wrap; font-size: 12px; color: var(--secondary-text-color); }
  .legend span { display: inline-flex; align-items: center; gap: 5px; }
  .legend i { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
  .lanes { display: flex; flex-direction: column; gap: 6px; }
  .lane { display: grid; grid-template-columns: 38px 1fr; align-items: center; gap: 8px; }
  .lane > span { font-size: 13px; font-weight: 600; color: var(--secondary-text-color); }
  .lane.today > span { color: var(--hc-accent); }
  .bar { position: relative; height: 30px; border-radius: 8px; overflow: hidden; background: var(--hc-soft); cursor: pointer; touch-action: none; }
  .bar b { position: absolute; top: 0; bottom: 0; box-sizing: border-box; border-right: 2px solid var(--card-background-color, #1c1c1c); font-size: 11px; font-weight: 600; display: flex; align-items: center; padding-left: 8px; overflow: hidden; white-space: nowrap; }
  .bar b.sel { outline: 3px solid var(--primary-text-color); outline-offset: -3px; z-index: 1; border-radius: 6px; }
  .bar.ed { height: 38px; }
  .edgrid .lane { grid-template-columns: 50px 1fr; }
  .edgrid .ticks { margin-left: 58px; }
  .lane .dl { cursor: grab; touch-action: none; user-select: none; padding: 8px 0; border-radius: 6px; }
  .lane .dl::before { content: "⠿"; margin-right: 3px; opacity: .5; }
  .lane.copysrc .dl { color: var(--hc-accent); }
  .lane.copydst .bar { outline: 2px dashed var(--hc-accent); outline-offset: 2px; }
  .bar .g { position: absolute; top: 3px; bottom: 3px; width: 8px; margin-left: -4px; border-radius: 4px; background: #fff; box-shadow: 0 1px 4px rgba(0,0,0,.6); z-index: 2; cursor: ew-resize; pointer-events: none; }
  .bar.ed b { cursor: grab; }
  .bar.dragging, .bar.dragging b { cursor: grabbing; }
  .bar .bubble { position: absolute; top: 0; transform: translate(-50%, 0); background: var(--primary-text-color); color: var(--card-background-color, #1c1c1c); font-size: 12px; font-weight: 700; padding: 2px 6px; border-radius: 6px; z-index: 3; pointer-events: none; }
  .ticks { display: flex; justify-content: space-between; font-size: 10px; color: var(--secondary-text-color); margin-left: 46px; font-variant-numeric: tabular-nums; }
  .hint { font-size: 11px; color: var(--secondary-text-color); line-height: 1.4; }
  .warnline { font-size: 12px; color: var(--hc-warn); }
  /* Editor: grid plus side panel on wide screens, one day as a list on a phone */
  .dbox.wide { width: min(1180px, 96vw); }
  .edgrid { display: grid; grid-template-columns: 1fr 300px; gap: 18px; }
  .panel { display: flex; flex-direction: column; gap: 10px; padding: 14px; border-radius: 14px; background: var(--hc-soft); }
  .trow { display: grid; grid-template-columns: 44px 44px 1fr 44px; align-items: center; gap: 6px; }
  .trow .adj { width: 44px; height: 44px; border-radius: 10px; }
  .trow b { text-align: center; font-size: 18px; font-variant-numeric: tabular-nums; }
  .choices { display: grid; grid-template-columns: repeat(auto-fill, minmax(78px, 1fr)); gap: 6px; }
  .edgrid .chip[data-tool], .edgrid .choice { touch-action: none; }
  .pghost { position: fixed; z-index: 11; pointer-events: none; transform: translate(-50%, -140%); padding: 4px 10px; border-radius: 10px; font-size: 12px; font-weight: 700; box-shadow: 0 4px 12px rgba(0,0,0,.4); }
  .choice { min-height: 48px; padding: 6px 12px; border-radius: 12px; font-size: 14px; font-weight: 700; flex-direction: column; align-items: flex-start; background: var(--card-background-color, #1c1c1c); color: var(--primary-text-color); }
  .choice small { font-size: 11px; font-weight: 500; opacity: .8; }
  .pts { display: flex; flex-direction: column; gap: 6px; }
  .pt { display: grid; grid-template-columns: 96px 1fr auto 40px; gap: 6px; align-items: center; }
  .pt .by { display: flex; align-items: center; gap: 2px; font-size: 13px; color: var(--secondary-text-color); }
  .pt input[type="time"] { height: 40px; font: inherit; font-size: 15px; background: var(--hc-soft); color: inherit; border: 0; border-radius: 8px; padding: 0 6px; color-scheme: light dark; }
  .pt select { height: 40px; font: inherit; background: var(--hc-soft); color: inherit; border: 0; border-radius: 8px; padding: 0 6px; }
  .pt .rm { width: 40px; height: 40px; border-radius: 8px; background: var(--hc-soft); color: var(--secondary-text-color); }
  @media (max-width: 899px) { .edgrid { grid-template-columns: 1fr; } }

  /* Today: every room on one timeline, and what comes next */
  .tlane[data-e] { cursor: pointer; }
  .tlane { display: grid; grid-template-columns: minmax(80px, 140px) 1fr; align-items: center; gap: 10px; }
  .tlane > span { font-size: 13px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tbar { position: relative; height: 22px; border-radius: 6px; overflow: hidden; background: var(--hc-soft); }
  .tbar b { position: absolute; top: 0; bottom: 0; box-sizing: border-box; border-right: 2px solid var(--card-background-color, #1c1c1c); }
  .tbar .over { position: absolute; top: 0; bottom: 0; background: repeating-linear-gradient(135deg, var(--hc-override) 0 4px, transparent 4px 8px); }
  .tbar .now { position: absolute; top: 0; bottom: 0; width: 2px; background: var(--primary-text-color); }
  .tbar .nosch { position: absolute; inset: 0; display: flex; align-items: center; padding-left: 8px; font-size: 11px; color: ${SUN}; background: repeating-linear-gradient(135deg, color-mix(in srgb, ${SUN} 10%, transparent) 0 6px, transparent 6px 12px); }
  .tticks { margin-left: 150px; }
  .coming { display: flex; flex-direction: column; gap: 6px; }
  .learnv, .shadowv { display: flex; flex-direction: column; gap: 12px; }
  .note.shadown { background: color-mix(in srgb, var(--info-color, #039be5) 12%, transparent); }
  .srow { display: grid; grid-template-columns: 96px 1fr; gap: 8px; font-size: 13px; }
  .srow b { font-weight: 500; }
  .sstrip { width: 100%; height: 18px; align-self: center; background: color-mix(in srgb, var(--secondary-text-color) 8%, transparent); border-radius: 3px; }
  .sstrip .sw, .skey.sw { fill: var(--info-color, #039be5); background: var(--info-color, #039be5); }
  .sstrip .sd, .skey.sd { fill: var(--hc-heat, #ff5722); background: var(--hc-heat, #ff5722); }
  .skey { display: inline-block; width: 10px; height: 8px; border-radius: 2px; margin: 0 4px 0 8px; }
  .srow small, .snote { display: block; color: var(--secondary-text-color); font-size: 12px; }
  .lsec { display: flex; flex-direction: column; gap: 6px; }
  .lsec h4 { margin: 4px 0 0; font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); font-weight: 500; }
  .litem { display: grid; grid-template-columns: 22px 1fr; gap: 8px; align-items: start; font-size: 13px; cursor: pointer; }
  .litem ha-icon { --mdc-icon-size: 18px; color: var(--secondary-text-color); }
  .litem.proven ha-icon { color: var(--success-color, #43a047); }
  .litem small { display: block; color: var(--secondary-text-color); font-size: 12px; }
  .lsec h4.lh { display: flex; justify-content: space-between; }
  .lsec h4.lh em { font-style: normal; text-transform: none; letter-spacing: 0; }
  .lbar { display: grid; grid-template-columns: 130px 1fr 64px; gap: 10px; align-items: center; font-size: 13px; cursor: pointer; }
  .lbar small { text-align: right; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .lbar .trk { height: 8px; border-radius: 4px; background: var(--hc-soft); overflow: hidden; }
  .lbar .trk b { display: block; height: 100%; border-radius: 4px; background: var(--hc-accent); }
  .lbar.proven .trk b { background: var(--success-color, #43a047); }
  .lbar.stalled .trk b { background: var(--warning-color, #ffa726); }
  .lbar .lnote { grid-column: 1 / -1; font-style: normal; font-size: 12px; color: var(--secondary-text-color); margin-top: -4px; }
  .lhold { cursor: pointer; font-size: 13px; }
  .ltable { display: grid; grid-template-columns: 1.6fr 1fr 1fr 1.4fr; gap: 2px 8px; font-size: 12px; font-variant-numeric: tabular-nums; }
  .ltable span:nth-child(4n+1) { color: var(--secondary-text-color); }
  .ltable span:nth-child(-n+4) { color: var(--secondary-text-color); font-size: 11px; }
  .lplot { cursor: default; }
  .lplot svg { pointer-events: none; }
  .lplot .band { position: absolute; top: 0; bottom: 0; }
  .lplot .band.alt { background: color-mix(in srgb, var(--primary-text-color) 6%, transparent); }
  .lplot small { position: absolute; font-size: 10px; color: var(--secondary-text-color); white-space: nowrap; }
  .lplot .band small { top: 4px; left: 0; right: 0; text-align: center; }
  .lplot .dot { position: absolute; width: 10px; height: 10px; margin: -5px 0 0 -5px; padding: 0; border-radius: 50%; border: 2px solid var(--c, var(--hc-accent)); background: var(--c, var(--hc-accent)); cursor: pointer; }
  .lplot .dot.hollow, .dotkey.hollow { background: transparent; }
  .lplot .dot.night { --c: ${PALETTE[0]}; }
  .lplot .dot.curve { --c: var(--hc-fire); }
  .lplot path.mdl { stroke: var(--primary-text-color); stroke-width: 2; stroke-dasharray: 5 4; }
  .lplot path.fit { stroke: var(--hc-fire); stroke-width: 3; }
  .lplot .steady { position: absolute; left: 0; right: 0; background: color-mix(in srgb, var(--success-color, #43a047) 16%, transparent); }
  .lplot .steady small { left: 6px; bottom: 2px; color: var(--success-color, #43a047); }
  .lplot .zero { position: absolute; left: 0; right: 0; border-top: 1px solid var(--divider-color, rgba(127,127,127,.4)); }
  .lplot .obar { position: absolute; padding: 0; border: 0; border-radius: 2px; background: var(--c, var(--hc-accent)); opacity: .75; cursor: pointer; }
  .lplot .mark { position: absolute; top: 0; bottom: 0; border-left: 1px dashed var(--hc-accent); }
  .lplot .mark small { top: 2px; right: 4px; color: var(--hc-accent); }
  .lplot .tocome { position: absolute; top: 0; bottom: 0; right: 0; }
  .lplot .tocome small { top: 4px; left: 0; right: 0; text-align: center; }
  .dotkey { display: inline-block; width: 8px; height: 8px; margin-right: 4px; border-radius: 50%; border: 2px solid var(--c, var(--secondary-text-color)); background: var(--c, transparent); vertical-align: -1px; box-sizing: content-box; }
  .blegend i.set { width: 14px; }
  .ldetail:empty { display: none; }
  .ldetail { color: var(--primary-text-color); }
  .boilv { display: flex; flex-direction: column; gap: 8px; }
${BOILER_SERIES.map((k) => `  .boilv.off-${k} [data-s="${k}"] { display: none; }`).join("\n")}
  .blane { display: grid; grid-template-columns: 40px 1fr; gap: 6px; font-size: 10px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .blane.bstrip { --strip: 19px; }
  .blane.bstrip.two { --strip: 33px; }
  .bchart { position: relative; height: calc(150px + var(--strip, 0px)); border-radius: 6px; background: var(--hc-soft); overflow: hidden; cursor: crosshair; touch-action: pan-y; user-select: none; }
  .bchart > .bsel { position: absolute; top: 0; bottom: 0; background: color-mix(in srgb, var(--primary-text-color) 18%, transparent); border-left: 1px solid var(--primary-text-color); border-right: 1px solid var(--primary-text-color); pointer-events: none; }
  .bzoom { display: flex; align-items: center; gap: 4px; font-size: 13px; font-weight: 500; font-variant-numeric: tabular-nums; }
  .bzoom span { flex: 1; }
  .bzoom .zb { width: 34px; height: 34px; border-radius: 10px; background: var(--hc-soft); color: var(--primary-text-color); }
  .bzoom .zb ha-icon { --mdc-icon-size: 20px; }
  .bchart.small { height: 50px; }
  .bchart svg { position: absolute; top: 0; left: 0; width: 100%; height: calc(100% - var(--strip, 0px)); }
  .bchart path { fill: none; stroke-width: 2; vector-effect: non-scaling-stroke; stroke-linejoin: round; }
  .bchart path.flow { stroke: var(--hc-fire); }
  .bchart path.ret { stroke: var(--hc-water); }
  .bchart path.mod { stroke: var(--hc-accent); }
  .bchart path.set { stroke: var(--primary-text-color); stroke-width: 1; stroke-dasharray: 4 3; opacity: .6; }
  .bchart > b.cond { position: absolute; left: 0; right: 0; border-top: 1px dotted var(--hc-water); opacity: .7; }
  .bchart > i { position: absolute; }
  .bchart > i.dem { top: 0; bottom: 0; background: color-mix(in srgb, var(--hc-fire) 14%, transparent); }
  .bchart > i.fire, .bchart > i.dhw { bottom: 3px; height: 8px; border-radius: 2px; }
  .bchart > i.pump { bottom: 17px; height: 8px; border-radius: 2px; }
  .baxis { display: flex; flex-direction: column; justify-content: space-between; text-align: right; padding-bottom: var(--strip, 0px); }
  .boilv .ticks { margin-left: 46px; }
  .blegend { display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 12px; color: var(--secondary-text-color); }
  .blegend .lg { display: inline-flex; align-items: center; min-height: 28px; padding: 0 8px; border-radius: 14px; font-size: 12px; color: var(--primary-text-color); background: var(--hc-soft); }
  .blegend .lg.off { opacity: .45; text-decoration: line-through; }
  .blegend i { display: inline-block; width: 12px; height: 4px; border-radius: 2px; margin-right: 4px; vertical-align: 3px; }
  .bchart > i.fire, .blegend i.fire, .blegend i.flow { background: var(--hc-fire); }
  .bchart > i.dhw, .blegend i.dhw { background: var(--hc-dhw); }
  .bchart > i.pump, .blegend i.pump { background: var(--hc-water); }
  .blegend i.ret { background: var(--hc-water); }
  .blegend i.mod { background: var(--hc-accent); }
  .blegend i.set { height: 0; border-top: 2px dashed var(--primary-text-color); opacity: .6; }
  .rlanes { display: flex; flex-direction: column; gap: 3px; margin-left: 46px; }
  .rlane { position: relative; height: 18px; border-radius: 4px; background: var(--hc-soft); overflow: hidden; cursor: pointer; }
  .rlane i { position: absolute; top: 0; bottom: 0; }
  .rlane span { position: absolute; left: 2px; top: 0; line-height: 18px; font-size: 11px; color: var(--primary-text-color); white-space: nowrap; padding: 0 4px; border-radius: 3px; background: color-mix(in srgb, var(--card-background-color, #fff) 70%, transparent); }
  .rlane i.winner, .blegend i.winner { background: var(--hc-heat); }
  .rlane i.calls_for_heat, .blegend i.calls_for_heat { background: color-mix(in srgb, var(--hc-heat) 45%, transparent); }
  .rlane i.passenger, .blegend i.passenger { background: repeating-linear-gradient(135deg, var(--hc-heat) 0 3px, transparent 3px 6px); opacity: .7; }
  .blegend i.winner, .blegend i.calls_for_heat, .blegend i.passenger { height: 10px; vertical-align: -1px; }
  .blegend i.cond { height: 0; border-top: 2px dotted var(--hc-water); }
  .blegend i.fire, .blegend i.dhw, .blegend i.dem, .blegend i.pump { height: 10px; vertical-align: -1px; }
  .blegend i.dem { background: color-mix(in srgb, var(--hc-fire) 25%, transparent); }
  .coming h4 { margin: 4px 0 0; font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); font-weight: 500; }
  .citem { display: grid; grid-template-columns: 46px 10px 1fr; gap: 8px; align-items: center; font-size: 13px; }
  .citem b { font-variant-numeric: tabular-nums; }
  .citem i { width: 10px; height: 10px; border-radius: 50%; }
  .citem small { display: block; color: var(--secondary-text-color); font-size: 12px; }
  /* Presets dialog: rooms by presets */
  .pgrid { display: grid; gap: 6px; align-items: center; overflow-x: auto; }
  .pgrid .ph { min-height: 40px; border-radius: 10px; background: var(--hc-soft); color: var(--primary-text-color); font-size: 13px; font-weight: 600; gap: 6px; padding: 0 8px; }
  .pgrid .ph i { width: 10px; height: 10px; border-radius: 50%; display: inline-block; }
  .pgrid .rn { font-size: 13px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .pgrid .cell { min-height: 40px; border-radius: 10px; font-size: 14px; font-weight: 600; font-variant-numeric: tabular-nums; background: var(--hc-soft); color: var(--primary-text-color); border: 1px solid transparent; }
  .pgrid .cell.nu { background: transparent; color: var(--secondary-text-color); font-size: 11px; font-weight: 500; border: 1px dashed var(--divider-color, #3a3a3a); }
  .pgrid .cell.sel { border-color: var(--hc-accent); color: var(--hc-accent); }
  .cedit { display: flex; align-items: center; gap: 8px; padding: 12px; border-radius: 12px; border: 1px solid var(--hc-accent); background: color-mix(in srgb, var(--hc-accent) 8%, transparent); }
  .cedit > div { flex: 1; }
  .cedit .adj { width: 40px; height: 40px; border-radius: 10px; }
  .cedit b { font-size: 18px; min-width: 64px; text-align: center; font-variant-numeric: tabular-nums; }
  .cedit .cval { display: flex; align-items: center; justify-content: center; min-width: 64px; font-size: 18px; font-weight: 700; }
  .cedit .cval input { width: 3.2em; font: inherit; color: inherit; text-align: right; font-variant-numeric: tabular-nums; background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 4px 2px; }
  .cedit .cval input:hover, .cedit .cval input:focus { border-color: var(--hc-accent); outline: none; background: var(--hc-soft); }
  .cedit .adj { touch-action: none; user-select: none; -webkit-user-select: none; }
  .pform { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
  .pform input[type="text"] { flex: 1; min-width: 120px; height: 40px; font: inherit; background: var(--hc-soft); color: inherit; border: 0; border-radius: 10px; padding: 0 10px; }
  .pform input[type="color"] { width: 44px; height: 40px; border: 0; background: none; padding: 0; }

  /* Dialogs: over the card, full screen on a phone */
  .dlg { position: fixed; inset: 0; z-index: 10; display: flex; align-items: center; justify-content: center; background: rgba(0,0,0,.55); }
  .dbox { width: min(420px, 100vw); max-height: 100vh; overflow: auto; box-sizing: border-box; padding: 18px 20px; border-radius: 20px; background: var(--card-background-color, var(--ha-card-background, #1c1c1c)); color: var(--primary-text-color); display: flex; flex-direction: column; gap: 14px; }
  @media (max-width: 500px) { .dbox { width: 100vw; height: 100vh; border-radius: 0; } }
  .dhead { display: flex; align-items: flex-start; gap: 10px; }
  .dhead > div { flex: 1; min-width: 0; }
  .dtitle { font-size: 18px; font-weight: 600; }
  .edroom { height: 40px; min-width: 220px; max-width: 100%; font: inherit; font-weight: 500; background: var(--hc-soft); color: var(--primary-text-color); border: 0; border-radius: 10px; padding: 0 10px; }
  .dsub { font-size: 12px; color: var(--secondary-text-color); }
  .dclose { width: 40px; height: 40px; border-radius: 50%; background: var(--hc-soft); color: var(--primary-text-color); flex: none; }
  .dset { display: flex; align-items: center; justify-content: center; gap: 18px; }
  .dset .adj { width: 48px; height: 48px; border-radius: 12px; }
  .dval { font-size: 34px; font-weight: 700; font-variant-numeric: tabular-nums; text-align: center; min-width: 110px; }
  .dval .dv { display: flex; align-items: baseline; justify-content: center; }
  .dval .dv input { width: 3.4em; font: inherit; color: inherit; text-align: right; font-variant-numeric: tabular-nums; background: transparent; border: 1px solid transparent; border-radius: 10px; padding: 0 2px; }
  .dval .dv input:hover, .dval .dv input:focus { border-color: var(--hc-accent); outline: none; background: var(--hc-soft); }
  .dval small { display: block; font-size: 12px; font-weight: 400; color: var(--secondary-text-color); }
  fieldset { border: 0; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
  legend { font-size: 12px; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); margin-bottom: 6px; padding: 0; }
  .opt { display: flex; align-items: center; gap: 12px; min-height: 48px; padding: 6px 12px; border-radius: 12px; border: 1px solid var(--divider-color, #2e2e2e); cursor: pointer; }
  .opt:has(input:checked) { border-color: var(--hc-accent); background: color-mix(in srgb, var(--hc-accent) 10%, transparent); }
  .opt input { accent-color: var(--hc-accent); width: 20px; height: 20px; margin: 0; flex: none; }
  .opt span { display: flex; flex-direction: column; }
  .opt b { font-size: 14px; font-weight: 600; }
  .opt small { font-size: 12px; color: var(--secondary-text-color); }
  .opt input[type="datetime-local"] { width: auto; height: auto; accent-color: auto; font: inherit; background: var(--hc-soft); color: inherit; border: 0; border-radius: 8px; padding: 6px 8px; margin-top: 4px; }
  .dbtns { display: flex; gap: 8px; }
  .row.win { border-color: color-mix(in srgb, var(--hc-fire) 45%, transparent); background: color-mix(in srgb, var(--hc-fire) 8%, transparent); }
  .rinfo { min-width: 0; cursor: pointer; }
  .rname { font-size: 14px; font-weight: 500; color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .rrole { font-size: 11px; color: var(--secondary-text-color); display: flex; align-items: center; gap: 3px; white-space: nowrap; overflow: hidden; }
  .rrole ha-icon { --mdc-icon-size: 13px; flex: none; }
  .rtext { overflow: hidden; text-overflow: ellipsis; }
  .row.win .rrole { color: var(--hc-fire); font-weight: 600; }
  .row.along .rrole { color: var(--hc-heat); }
  .row.paused .rrole { color: var(--hc-heat); }
  .row.away .rrole { color: var(--secondary-text-color); }
  /* Waiting: below target, but nothing heats it; calmer than Calls for heat. */
  .row.waiting .rrole { opacity: .7; }
  /* Room temperature is the main reading: larger and bolder than the target. */
  .rcur { display: flex; align-items: center; justify-content: center; gap: 2px; font-size: 20px; font-weight: 600; color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .rcur ha-icon { --mdi-icon-size: 16px; --mdc-icon-size: 16px; color: var(--secondary-text-color); }
  .set { display: flex; align-items: center; gap: 2px; }
  .adj { width: 28px; height: 28px; border-radius: 8px; background: var(--hc-soft); color: var(--primary-text-color); }
  .adj ha-icon { --mdc-icon-size: 18px; }
  .adj:active:not(:disabled) { transform: scale(.92); }
  .rtgt { font-size: 14px; font-weight: 500; min-width: 46px; text-align: center; color: var(--primary-text-color); }
  .row.off .rtgt, .row.paused .rtgt { opacity: .4; }
  .row.pending .rtgt { color: var(--hc-heat); opacity: 1; }
  .mode { width: 32px; height: 32px; border-radius: 50%; background: var(--hc-soft); color: var(--secondary-text-color); }
  .mode ha-icon { --mdc-icon-size: 18px; }
  .row.heat .mode { background: var(--hc-heat); color: #fff; }
  /* Heats along only (Drives the heat source off): on, but never fires the boiler, so a ring instead of a filled button. */
  .row.follows .mode, #hmode.follows { background: transparent; color: var(--hc-heat); box-shadow: inset 0 0 0 2px var(--hc-heat); }
  .row.paused .mode { background: var(--hc-soft); color: var(--hc-heat); opacity: 1; cursor: pointer; }
  .row.unavailable { opacity: .45; }
  /* One room: its Heat/Off sits in the header, the row loses that column. */
  .gohouse { flex: none; width: 32px; height: 32px; border-radius: 50%; background: var(--hc-soft); color: var(--primary-color, #03a9f4); }
  .gohouse ha-icon { --mdc-icon-size: 18px; }
  .gohouse[hidden] { display: none; }
  #hmode { display: none; flex: none; }
  .single #hmode { display: flex; }
  .single .rgrid { grid-template-columns: minmax(0,3fr) minmax(56px,2fr) auto; }
  .single .row .mode { display: none; }
  #hmode.heat { background: var(--hc-heat); color: #fff; }
  #hmode.paused { background: var(--hc-soft); color: var(--hc-heat); opacity: 1; cursor: pointer; }
  .empty { font-size: 13px; color: var(--secondary-text-color); padding: 4px 2px; }

  @keyframes shower {
    0%   { clip-path: inset(0 0 45% 0); }
    100% { clip-path: inset(0 0 0 0); }
  }
  @keyframes drop {
    0%   { transform: translateY(0)   rotate(45deg) scale(.3); opacity: 0; }
    25%  { transform: translateY(0)   rotate(45deg) scale(1);  opacity: 1; }
    100% { transform: translateY(9px) rotate(45deg) scale(1);  opacity: 0; }
  }
  @keyframes drip {
    0%   { transform: translateY(-2px); opacity: .5; }
    60%  { transform: translateY(1px);  opacity: 1;  }
    100% { transform: translateY(2px);  opacity: .5; }
  }
  @keyframes pulse { 0%, 100% { opacity: 1; } 50% { opacity: .75; } }
  @keyframes flicker {
    0%   { transform: rotate(-1.5deg) scaleY(1);    opacity: .9; }
    20%  { transform: rotate(1.8deg)  scaleY(1.12); opacity: 1;  }
    40%  { transform: rotate(-.8deg)  scaleY(.94);  opacity: .8; }
    60%  { transform: rotate(1.2deg)  scaleY(1.08); opacity: 1;  }
    80%  { transform: rotate(-1.8deg) scaleY(.97);  opacity: .85;}
    100% { transform: rotate(-1.5deg) scaleY(1);    opacity: .9; }
  }
  @media (prefers-reduced-motion: reduce) { .burning #flame, .dhw #flame, #fault, #drop { animation: none !important; } .coldwater #flame { clip-path: none; } .coldwater #drip { display: none; } }
  /* Narrow card (phone, small grid cell): room name and role get the space. */
  @container (max-width: 360px) { .rgrid { gap: 4px; } .rcur { font-size: 18px; } .rcur ha-icon { display: none; } }
`;

  // src/today.js
  var TodayMixin = {
    // ------------------------------------------------------------ week view
    _presetColor(P, p) {
      const notUsed = p !== "off" && P[p] && P[p].temperature === null;
      return notUsed || !P[p] ? P.off.color : P[p].color;
    },
    _bars(blocks, P, label = true) {
      return blocks.map(([a, e, p], i) => {
        const lab = label && e - a >= 120 && P[p] ? esc(P[p].name) : "";
        return `<b data-i="${esc(i)}" style="left:${a / 1440 * 100}%;width:${(e - a) / 1440 * 100}%;background:${esc(this._presetColor(P, p))};color:${p === "off" ? "#c8c8c8" : "#1c1c1c"}">${lab}</b>`;
      }).join("");
    },
    _renderWeek(scheduled) {
      const box = this._el.weekv;
      const withWeek = scheduled.filter((r) => Array.isArray(this._state(r.entity).attributes.schedule));
      if (!withWeek.some((r) => r.entity === this._weekRoom))
        this._weekRoom = withWeek.length ? withWeek[0].entity : null;
      if (!this._weekRoom) {
        box.innerHTML = `<div class="empty">${esc(tr("No room has a schedule yet: Make schedule on a room first."))}</div>`;
        return;
      }
      const a = this._state(this._weekRoom).attributes;
      const P = presetMap(a);
      const days = weekBlocks(a.schedule);
      const today = ((/* @__PURE__ */ new Date()).getDay() + 6) % 7;
      const used = new Set(days.flat().map((b) => b[2]));
      const key = JSON.stringify([
        this._weekRoom,
        a.schedule,
        a.presets,
        today,
        withWeek.map((r) => r.entity),
        a.schedule_state,
        a.drives_heat_source
      ]);
      if (key === this._weekKey) return;
      this._weekKey = key;
      box.innerHTML = `
      <div class="chips">${withWeek.map((r) => `<button class="chip${r.entity === this._weekRoom ? " on" : ""}" data-e="${esc(r.entity)}">${esc(r.label)}</button>`).join("")}</div>
      <div class="legend">${[...used].map((p) => `<span><i style="background:${esc(this._presetColor(P, p))}"></i>${esc(P[p] ? P[p].name : p)}${P[p] && P[p].temperature !== null && p !== "off" ? ` ${fmt(P[p].temperature)}°` : ""}</span>`).join("")}</div>
      <div class="ticks"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div>
      <div class="lanes">${days.map((b, d) => `<div class="lane${d === today ? " today" : ""}" data-d="${esc(d)}"><span>${esc(dayNames()[d])}</span><div class="bar" role="button" aria-label="${esc(tr("Edit {name}", { name: dayNames()[d] }))}">${this._bars(b, P)}</div></div>`).join("")}</div>
      ${a.drives_heat_source === false ? `<div class="hint along"><ha-icon icon="mdi:radiator" style="--mdc-icon-size:14px;vertical-align:-2px"></ha-icon> ${esc(tr(ALONG_TEXT))}</div>` : ""}
      <div class="hint">${esc(tr("Tap a day to edit it. Away and open windows still win over the schedule."))}</div>
      <div class="dbtns"><button class="btn presets">${esc(tr("Presets"))}</button><button class="btn copy">${esc(tr("Copy to room…"))}</button>${a.schedule_state === "off" ? `<button class="btn on">${esc(tr("Turn schedule on"))}</button>` : `<button class="btn off">${esc(tr("Turn off schedule"))}</button>`}</div>`;
      box.querySelectorAll(".chip").forEach(
        (c) => c.addEventListener("click", () => {
          this._weekRoom = c.dataset.e;
          this._weekKey = null;
          this._update();
        })
      );
      box.querySelectorAll(".lane").forEach((l) => l.addEventListener("click", () => this._editor(this._weekRoom, Number(l.dataset.d))));
      box.querySelector(".copy").addEventListener("click", () => this._copyDialog(this._weekRoom));
      box.querySelector(".presets").addEventListener("click", () => this._presetsDialog());
      const off = box.querySelector(".off");
      if (off)
        off.addEventListener(
          "click",
          () => this._call(INTEGRATION, "set_schedule", { entity_id: this._weekRoom, scheduling: "off" })
        );
      const on = box.querySelector(".on");
      if (on)
        on.addEventListener(
          "click",
          () => this._call(INTEGRATION, "set_schedule", { entity_id: this._weekRoom, scheduling: "on" })
        );
    },
    // ----------------------------------------------------------- today view
    // Every room on one timeline for today, and the changes still to come.
    _renderToday(rooms) {
      const box = this._el.todayv;
      const now = /* @__PURE__ */ new Date();
      const nowMin = now.getHours() * 60 + now.getMinutes();
      const key = JSON.stringify([
        rooms.map((r) => [
          r.entity,
          this._state(r.entity).attributes.schedule,
          this._state(r.entity).attributes.override,
          this._state(r.entity).attributes.schedule_state
        ]),
        Math.floor(nowMin / 5)
      ]);
      if (key === this._todayKey) return;
      this._todayKey = key;
      const coming = [];
      const lanes = rooms.map((r) => this._todayLane(r, now, coming));
      box.innerHTML = `
      <div class="dsub">${esc(tr("Today · {day}", { day: daysFull()[(now.getDay() + 6) % 7] }))}</div>
      <div class="ticks tticks"><span>00</span><span>06</span><span>12</span><span>18</span><span>24</span></div>
      <div class="lanes">${lanes.join("")}</div>
      <div class="coming"><h4>${esc(tr("Coming up"))}</h4>${comingHtml(coming)}</div>`;
      box.querySelectorAll(".tlane[data-e]").forEach(
        (l) => l.addEventListener("click", () => {
          if (l.dataset.act === "make") this._makeDialog(l.dataset.e);
          else this._editor(l.dataset.e, ((/* @__PURE__ */ new Date()).getDay() + 6) % 7);
        })
      );
    },
    // One room's lane in the Today view; its changes still to come go to `coming`.
    _todayLane(r, now, coming) {
      const a = this._state(r.entity).attributes;
      if (a.schedule_state === "none" || a.schedule_state === "blocked") {
        return `<div class="tlane" role="button" data-e="${esc(r.entity)}" data-act="make"><span>${esc(r.label)}</span><div class="tbar"><div class="nosch">${esc(tr("No schedule · holds {temp}°", { temp: fmt(a.temperature) }))}</div></div></div>`;
      }
      if (a.schedule_state === "off" || !Array.isArray(a.schedule)) {
        return `<div class="tlane"><span>${esc(r.label)}</span><div class="tbar"><div class="nosch" style="color:var(--secondary-text-color);background:none">${esc(tr("Scheduling off"))}</div></div></div>`;
      }
      const nowMin = now.getHours() * 60 + now.getMinutes();
      const P = presetMap(a);
      const blocks = todayBlocks(a.schedule, now);
      if (a.schedule_state === "active") coming.push(...this._todayChanges(blocks, nowMin, r.label, P));
      const over = a.override ? this._todayOverride(a.override, r.label, now, coming) : "";
      const bars = blocks.map(
        ([a1, e1, p]) => `<b style="left:${dayPct(a1)};width:${dayPct(e1 - a1)};background:${esc(this._presetColor(P, p))}"></b>`
      ).join("");
      return `<div class="tlane" role="button" aria-label="${esc(tr("Edit {name}", { name: r.label }))}" data-e="${esc(r.entity)}" data-act="edit"><span>${esc(r.label)}</span><div class="tbar">${bars}${over}<div class="now" style="left:${dayPct(nowMin)}"></div></div></div>`;
    },
    // The switches still to come today.
    _todayChanges(blocks, nowMin, room, P) {
      const name = (p) => P[p] ? P[p].name : p;
      const label = (p) => `${name(p)}${P[p] && P[p].temperature !== null && p !== "off" ? ` ${fmt(P[p].temperature)}°` : ""}`;
      return blocks.map(([from, , p], i) => ({ from, p, i })).filter(({ from, i }) => from > nowMin && i > 0).map(({ from, p, i }) => ({
        at: from,
        room,
        text: `${name(blocks[i - 1][2])} → ${label(p)}`,
        color: this._presetColor(P, p)
      }));
    },
    // The hatched change by hand from now; its end today goes to `coming`.
    _todayOverride(override, room, now, coming) {
      const nowMin = now.getHours() * 60 + now.getMinutes();
      const until = override.until ? new Date(override.until) : null;
      const today = until && until.toDateString() === now.toDateString();
      const end = today ? until.getHours() * 60 + until.getMinutes() : 1440;
      if (until && end < 1440)
        coming.push({ at: end, room, text: tr("Change by hand ends"), color: "var(--hc-override)" });
      return `<div class="over" style="left:${dayPct(nowMin)};width:${dayPct(end - nowMin)}"></div>`;
    }
  };

  // src/card.js
  var HeatingControlCard = class extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._rows = /* @__PURE__ */ new Map();
      this._rowKey = "";
    }
    static getConfigElement() {
      return document.createElement("heating-control-card-editor");
    }
    static getStubConfig() {
      return {};
    }
    setConfig(config) {
      const c = { ...DEFAULTS, ...config || {} };
      const old = ["climate", "name", "paused", "heating_area"].filter((k) => c[k] !== void 0);
      if (old.length)
        console.warn(
          `heating-control-card: ${old.join(", ")} belonged to the YAML setup and are ignored. The card shows the rooms of Cloudless Multiroom Thermostat.`
        );
      if (c.thermostats && !Array.isArray(c.thermostats)) throw new Error("thermostats must be a list");
      if (c.colors != null && (typeof c.colors !== "object" || Array.isArray(c.colors)))
        throw new Error("colors must be a map, e.g. hot_water: orange");
      this._config = c;
      this._own = { ...config };
      this._applyColors(c.colors || {});
      this._rebuild();
      if (this._hass) this._update();
    }
    // The card's own HTML again: rows, views and their caches start over.
    _rebuild() {
      this._rows.forEach((r) => {
        clearTimeout(r.timer);
        clearTimeout(r.clear);
      });
      this._rows.clear();
      this._rowKey = "";
      this._learnKey = this._histKey = this._shadowKey = this._boilerKey = this._weekKey = this._todayKey = null;
      this._build();
    }
    set hass(hass) {
      this._hass = hass;
      if (setLanguage(hass && hass.language) && this._config) {
        const view = this._view;
        this._rebuild();
        this._view = view;
      }
      this._boilerFromIntegration();
      this._update();
    }
    // Inline custom properties on the host beat the :host defaults.
    _applyColors(colors) {
      Object.keys(colors).forEach((k) => {
        if (!COLORS[k])
          console.warn(`heating-control-card: unknown colors key "${k}". Known: ${Object.keys(COLORS).join(", ")}`);
      });
      Object.entries(COLORS).forEach(([k, [v]]) => {
        const val = cssColor(colors[k]);
        if (val) this.style.setProperty(v, val);
        else this.style.removeProperty(v);
      });
    }
    getCardSize() {
      return 2 + this._rooms().length;
    }
    getGridOptions() {
      return { columns: 12, min_columns: 6, rows: "auto" };
    }
    // Another page of Home Assistant, without reloading it.
    _goto(path) {
      this._closeDialog();
      window.history.pushState(null, "", path);
      const ev = new Event("location-changed", { bubbles: true, composed: true });
      ev.detail = { replace: false };
      window.dispatchEvent(ev);
    }
    // The button to the overview, while the integration's menu item is there.
    _houseLink() {
      this._el.house.hidden = !(this._hass.panels && this._hass.panels["cloudless-overview"]);
    }
    _build() {
      this.shadowRoot.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div id="fault"><ha-icon icon="mdi:alert-octagon"></ha-icon><div>${esc(tr("Boiler fault"))}<small>${esc(tr("The boiler reports a fault. Check its display; heating may not work."))}</small></div></div>
        <div class="head">
          <button class="icon" id="icon" title="${esc(tr("Boiler"))}"><ha-icon id="flame" icon="mdi:fire-off"></ha-icon><span id="drip"></span></button>
          <div class="htext" id="htext">
            <div class="title" id="title"></div>
            <div class="winner" id="winner"></div>
            <div class="sub" id="sub"></div>
            <div class="flowline" id="flowline"><ha-icon id="drop" icon="mdi:water"></ha-icon><span id="flowText"></span></div>
          </div>
          <button class="mode" id="hmode"><ha-icon id="hmicon" icon="mdi:radiator-off"></ha-icon></button>
          <button class="gohouse" id="house" title="${esc(tr("Open the overview"))}" aria-label="${esc(tr("Open the overview"))}" hidden><ha-icon icon="mdi:home-thermometer-outline"></ha-icon></button>
        </div>
        <div class="pills" id="pills">
          <button class="pill" id="spill"><ha-icon icon="mdi:clock-outline"></ha-icon><span id="spillText">${esc(tr("Schedule"))}</span></button>
          <button class="pill" id="gpill"><ha-icon icon="mdi:account-plus-outline"></ha-icon><span id="gpillText">${esc(tr("Guest mode"))}</span></button>
        </div>
        <div class="note shadown" id="shadown" role="button"><ha-icon icon="mdi:eye-outline"></ha-icon><span id="shadownText"></span></div>
        <div class="note" id="nosched"><ha-icon icon="mdi:alert"></ha-icon><span id="noschedText"></span></div>
        <div class="note" id="sched"><ha-icon icon="mdi:calendar-clock"></ha-icon><span>${esc(tr("Central heating switch is off"))}</span></div>
        <div class="note" id="warn"><ha-icon icon="mdi:alert"></ha-icon><span id="warnText"></span></div>
        <div class="tabs" id="tabs" role="tablist">
          ${TABS.map(([v, name]) => `<button role="tab" class="tab${v === "rooms" ? " on" : ""}" data-v="${esc(v)}">${esc(tr(name))}</button>`).join("")}
        </div>
        <div class="rooms" id="rooms"></div>
        <div class="todayv" id="todayv"></div>
        <div class="weekv" id="weekv"></div>
        <div class="shadowv" id="shadowv"></div>
        <div class="learnv" id="learnv"></div>
        <div class="boilv" id="boilv"></div>
      </ha-card>`;
      const $ = (id) => this.shadowRoot.getElementById(id);
      this._el = {
        card: this.shadowRoot.querySelector("ha-card"),
        title: $("title"),
        winner: $("winner"),
        sub: $("sub"),
        flame: $("flame"),
        hmode: $("hmode"),
        house: $("house"),
        hmicon: $("hmicon"),
        flowline: $("flowline"),
        flowText: $("flowText"),
        sched: $("sched"),
        warn: $("warn"),
        warnText: $("warnText"),
        rooms: $("rooms"),
        pills: $("pills"),
        spill: $("spill"),
        spillText: $("spillText"),
        gpill: $("gpill"),
        gpillText: $("gpillText"),
        nosched: $("nosched"),
        noschedText: $("noschedText"),
        tabs: $("tabs"),
        weekv: $("weekv"),
        todayv: $("todayv"),
        learnv: $("learnv"),
        boilv: $("boilv"),
        shadowv: $("shadowv"),
        shadown: $("shadown"),
        shadownText: $("shadownText")
      };
      this._view = "rooms";
      this.shadowRoot.querySelectorAll(".tab").forEach(
        (t) => t.addEventListener("click", () => {
          this._view = t.dataset.v;
          this._update();
        })
      );
      this._bindHead($);
    }
    // Taps on the header, pills and notes.
    _bindHead($) {
      $("spill").addEventListener("click", () => this._suspendTap());
      $("gpill").addEventListener("click", () => this._guestDialog());
      $("nosched").addEventListener("click", () => this._noSchedDialog());
      $("shadown").addEventListener("click", () => {
        this._view = "shadow";
        this._update();
      });
      $("icon").addEventListener("click", () => this._moreInfo(this._iconTarget));
      $("htext").addEventListener(
        "click",
        () => this._moreInfo(this._flowHead ? this._config.water_flow : this._winnerEntity)
      );
      $("fault").addEventListener("click", () => this._moreInfo(this._config.fault));
      $("house").addEventListener("click", () => this._goto("/cloudless-overview"));
      $("hmode").addEventListener("click", () => this._single && this._modeTap(this._single));
      $("flowline").addEventListener("click", (ev) => {
        ev.stopPropagation();
        this._moreInfo(this._config.water_flow);
      });
      $("sched").addEventListener("click", () => this._moreInfo(this._config.ch_enabled));
      $("warn").addEventListener("click", () => this._moreInfo(this._config.pressure));
    }
    _state(id) {
      return id && this._hass ? this._hass.states[id] : void 0;
    }
    _on(id) {
      const s = this._state(id);
      return !!s && s.state === "on";
    }
    // Why a room is held off: "window", "away", "manual" or null.
    _pauseReason(room) {
      const s = this._state(room.entity);
      const reason = s && s.attributes.paused_reason;
      return reason ? String(reason) : null;
    }
    // The integration's role for a room, or null (unknown value, or a climate
    // listed by hand that is not an integration room): then the card works the
    // role out itself.
    _roleOf(room) {
      const s = this._state(room.entity);
      const role = s && s.attributes.role;
      return ROLES.includes(role) ? role : null;
    }
    // A room climate of the Cloudless Multiroom Thermostat integration.
    _isIntegration(entityId) {
      const ent = this._hass.entities && this._hass.entities[entityId];
      return !!ent && ent.platform === INTEGRATION;
    }
    // Configured rooms, else every room of the integration sorted by name.
    _rooms() {
      const c = this._config;
      if (!c || !this._hass) return [];
      let list;
      if (c.thermostats) {
        list = c.thermostats.map((t) => typeof t === "string" ? { entity: t } : { ...t }).filter((t) => t.entity);
      } else {
        list = Object.keys(this._hass.states).filter((id) => id.startsWith("climate.") && this._isIntegration(id)).map((entity) => ({ entity }));
      }
      list.forEach((t) => {
        const s = this._state(t.entity);
        t.label = t.name || s && s.attributes.friendly_name || t.entity;
      });
      if (!c.thermostats) list.sort((a, b) => a.label.localeCompare(b.label));
      return list;
    }
    // The header speaks for the whole house: it reads every room of the
    // integration, also the ones a `thermostats` list leaves
    // out, so a card that shows only the living room still says the boiler is
    // heating for the bedroom. The rows stay the listed rooms.
    _houseRooms(rooms) {
      if (!this._config.thermostats) return rooms;
      const listed = new Set(rooms.map((r) => r.entity));
      const extra = Object.keys(this._hass.states).filter((id) => id.startsWith("climate.") && !listed.has(id) && this._isIntegration(id)).map((entity) => {
        const s = this._state(entity);
        const label = s && s.attributes.friendly_name || entity;
        return { entity, label };
      });
      return rooms.concat(extra);
    }
    // The rooms say themselves which one wins (is_winner).
    _winnerInfo(rooms) {
      const win = rooms.find((r) => {
        const s = this._state(r.entity);
        return s && s.attributes.is_winner === true;
      });
      if (!win) return { area: null, entity: null };
      const a = this._state(win.entity).attributes;
      return {
        area: win.label,
        entity: win.entity,
        target: num(a.effective_target ?? a.temperature),
        curr: num(a.current_temperature)
      };
    }
    _update() {
      if (!this._el || !this._hass) return;
      const rooms = this._rooms();
      const house = this._houseRooms(rooms);
      const b = this._boilerStatus();
      const w = this._winnerInfo(house);
      this._winnerEntity = w.entity;
      this._houseLink();
      const h = this._houseStatus(house, b.chDisabled);
      this._el.title.textContent = this._own.title === void 0 ? tr(this._config.title || "") : this._config.title || "";
      this._headline(b, h, w);
      const flowing = this._flowStatus(b, w);
      const icon = this._headerIcon(b, flowing);
      this._el.flame.setAttribute("icon", icon);
      const coldIcon = icon === "mdi:water-pump";
      this._iconTarget = this._iconTargetFor(b, coldIcon);
      const scheduled = this._updatePills(house);
      this._updateViews(house, scheduled);
      this._updateNoSchedule(scheduled);
      this._updateWarnings(b, h.chOff);
      this._updateCardClasses(b, coldIcon);
      this._updateRooms(rooms, b);
    }
    // Boiler state from the configured entities.
    _boilerStatus() {
      const c = this._config;
      const x = this._burner();
      return {
        ...x,
        // On a combi a hot water run wins: the flame is then for the tap.
        heating: x.chActive && x.firing && !x.dhw,
        pumping: x.chActive && !x.firing && !x.dhw,
        mod: this._modulation(x.firing),
        chDisabled: isOffState(this._state(c.ch_enabled)),
        ...this._pressure(),
        fault: !x.offline && this._on(c.fault)
      };
    }
    _burner() {
      const c = this._config;
      const boilerState = this._state(c.boiler);
      const flameState = this._state(c.flame);
      const offline = isBad(boilerState) || isBad(flameState);
      const chActive = !offline && isOnState(boilerState);
      const dhw = !offline && this._on(c.hot_water);
      const firing = !offline && (flameState ? isOnState(flameState) : chActive || dhw);
      return { offline, chActive, dhw, firing, flameState };
    }
    _modulation(firing) {
      const modState = this._state(this._config.modulation);
      return firing && modState ? num(modState.state) : null;
    }
    // CH pressure and whether it is outside the configured range.
    _pressure() {
      const c = this._config;
      const pState = this._state(c.pressure);
      const p = pState ? parseFloat(pState.state) : NaN;
      return {
        p,
        lowP: !isNaN(p) && p < Number(c.pressure_min),
        highP: !isNaN(p) && c.pressure_max != null && p > Number(c.pressure_max)
      };
    }
    // What the rooms of the house ask for.
    _houseStatus(house, chDisabled) {
      const inHeat = house.filter((r) => {
        const s = this._state(r.entity);
        return s && s.state !== "off" && !BAD.includes(s.state);
      });
      const anyHeat = inHeat.length > 0;
      const allPaused = anyHeat && inHeat.every((r) => this._pauseReason(r));
      const drives = (r) => {
        const a = this._attrs(r.entity);
        return !(a.drives_heat_source === false || a.role === "waiting");
      };
      return {
        anyHeat,
        allPaused,
        awayAll: allPaused && inHeat.every((r) => this._pauseReason(r) === "away"),
        chOff: chDisabled && inHeat.some((r) => !this._pauseReason(r) && drives(r)),
        // Integration roles: a calling room asks for the heat source, a waiting
        // room does not (it only heats along), so only the first counts as demand.
        calling: inHeat.filter((r) => this._roleOf(r) === "calls_for_heat"),
        waiting: inHeat.filter((r) => this._roleOf(r) === "waiting"),
        unread: house.filter((r) => this._isUnread(r))
      };
    }
    // Without a temperature, also when off; a held off room says why it is held instead.
    _isUnread(room) {
      const s = this._state(room.entity);
      if (!s || BAD.includes(s.state) || num(s.attributes.current_temperature) !== null) return false;
      return s.state === "off" || !this._pauseReason(room);
    }
    // A room's attributes, {} when it has no state.
    _attrs(entityId) {
      const s = this._state(entityId);
      return s ? s.attributes : {};
    }
    // What the boiler is doing, for the status line.
    _activity(b) {
      const modText = b.mod !== null ? ` · ${Math.round(b.mod)}%` : "";
      if (b.offline) return tr("thermostat offline");
      if (b.heating) return `${tr("boiler heating")}${modText}`;
      if (b.pumping) return tr("boiler pumping");
      if (b.dhw) return `${tr("boiler on for hot water")}${b.firing ? modText : ""}`;
      return tr("boiler idle");
    }
    // The header's two lines: who calls for heat and what the boiler does.
    _headline(b, h, w) {
      const e = this._el;
      const activity = this._activity(b);
      if (b.fault) {
        e.winner.textContent = tr("Boiler fault");
        e.sub.textContent = w.area ? tr("Heating for {room} may not work", { room: w.area }) : tr("Heating may not work");
      } else if (b.offline) {
        e.winner.textContent = tr("Thermostat offline");
        e.sub.textContent = w.area ? tr("{room} calls for heat · boiler status unknown", { room: w.area }) : tr("Boiler status unknown");
      } else if (w.area) {
        e.winner.textContent = w.area;
        const temps = w.curr !== null && w.target !== null ? `${fmt(w.curr)}° → ${fmt(w.target)}°` : "";
        e.sub.textContent = [temps, activity].filter(Boolean).join(" · ");
      } else {
        e.winner.textContent = idleHeadline(b, h);
        e.sub.textContent = idleSub(h, activity);
      }
    }
    // Water flow: nothing at 0, unavailable or without the option. Returns whether water flows.
    _flowStatus(b, w) {
      const e = this._el;
      const flowState = this._state(this._config.water_flow);
      const flow = flowState ? num(flowState.state) : null;
      const flowing = flow !== null && flow > 0;
      const flowText = flowing ? tr("{kind} at {flow} L/min", { kind: waterKind(b), flow: flow.toFixed(1) }) : "";
      this._flowHead = flowing && !(b.offline || b.fault || w.area);
      if (this._flowHead) e.winner.textContent = flowText;
      this._flowLine(flowing && !this._flowHead, b.dhw, flowText);
      return flowing;
    }
    // The small flow line under the temperatures.
    _flowLine(show, hot, text) {
      const e = this._el;
      e.flowline.classList.toggle("show", show);
      e.flowline.classList.toggle("hot", show && hot);
      e.flowText.textContent = show ? text : "";
    }
    _headerIcon(b, flowing) {
      const icons = [
        [b.offline, "mdi:lan-disconnect"],
        [b.fault, "mdi:alert-octagon"],
        [b.lowP || b.highP, "mdi:fire-alert"],
        [b.heating, "mdi:fire"],
        [b.pumping, "mdi:pump"],
        [b.dhw, "mdi:shower-head"],
        [flowing, "mdi:water-pump"]
      ];
      const hit = icons.find(([when]) => when);
      return hit ? hit[1] : "mdi:fire-off";
    }
    // The entity the header icon opens.
    _iconTargetFor(b, coldIcon) {
      const c = this._config;
      if (b.offline) return c.boiler;
      if (b.fault) return c.fault;
      if (b.dhw) return c.hot_water;
      if (coldIcon) return c.water_flow;
      return c.flame && b.flameState ? c.flame : c.boiler;
    }
    // Schedule and guest pills. Returns the rooms with a schedule state.
    _updatePills(house) {
      const e = this._el;
      const scheduled = house.filter((r) => this._attrs(r.entity).schedule_state !== void 0);
      const suspended = scheduled.some((r) => this._attrs(r.entity).schedules_suspended === true);
      e.spill.style.display = scheduled.length ? "" : "none";
      e.spill.classList.toggle("susp", suspended);
      e.spill.querySelector("ha-icon").setAttribute("icon", suspended ? "mdi:pause" : "mdi:clock-outline");
      e.spillText.textContent = suspended ? tr("Suspended") : tr("Schedule");
      e.spill.setAttribute(
        "aria-label",
        suspended ? tr("Schedules suspended, tap to resume") : tr("Schedules on, tap to suspend")
      );
      this._guest = this._guestEntity();
      const gs = this._state(this._guest);
      e.gpill.style.display = gs ? "" : "none";
      const guestOn = !!gs && gs.state === "on";
      e.gpill.classList.toggle("on", guestOn);
      e.gpillText.textContent = this._guestText(gs, guestOn);
      e.pills.style.display = scheduled.length || gs ? "" : "none";
      return scheduled;
    }
    _guestText(gs, guestOn) {
      if (!guestOn) return tr("Guest mode");
      return gs.attributes.until ? tr("Guest · until {time}", { time: this._when(gs.attributes.until) }) : tr("Guest · on");
    }
    // Views: Rooms, Week and Today once a room has schedules, Learning with the learning features on.
    _updateViews(house, scheduled) {
      const e = this._el;
      const learn = this._learningEntities();
      const shadow = this._shadowEntity();
      this._updateShadowNote(shadow);
      const shown = {
        rooms: true,
        shadow: !!shadow,
        today: !!scheduled.length,
        week: !!scheduled.length,
        learning: !!learn.progress,
        boiler: this._boilerEntities().length > 0
      };
      e.tabs.style.display = shown.shadow || shown.today || shown.learning || shown.boiler ? "" : "none";
      if (!shown[this._view]) this._view = "rooms";
      this.shadowRoot.querySelectorAll(".tab").forEach((t) => {
        t.style.display = shown[t.dataset.v] ? "" : "none";
        t.classList.toggle("on", t.dataset.v === this._view);
        t.setAttribute("aria-selected", t.dataset.v === this._view ? "true" : "false");
      });
      const boxes = {
        rooms: e.rooms,
        shadow: e.shadowv,
        today: e.todayv,
        week: e.weekv,
        learning: e.learnv,
        boiler: e.boilv
      };
      Object.entries(boxes).forEach(([v, box]) => box.style.display = this._view === v ? "" : "none");
      const renders = {
        shadow: () => this._renderShadow(shadow),
        learning: () => this._renderLearning(learn),
        boiler: () => this._renderBoiler(),
        week: () => this._renderWeek(scheduled),
        today: () => this._renderToday(
          house.filter((r) => this._state(r.entity) && this._state(r.entity).attributes.schedule_state !== void 0)
        )
      };
      if (renders[this._view]) renders[this._view]();
    }
    _updateNoSchedule(scheduled) {
      const e = this._el;
      const none = scheduled.filter((r) => this._state(r.entity).attributes.schedule_state === "none");
      e.nosched.classList.toggle("show", none.length > 0);
      e.noschedText.textContent = none.length ? trPlural(
        none.length,
        "1 room without a schedule · holds {temp}°",
        "{n} rooms without a schedule · holds {temp}°",
        { temp: fmt(num(this._state(none[0].entity).attributes.temperature) ?? 15, 0) }
      ) : "";
    }
    _updateWarnings(b, chOff) {
      const e = this._el;
      const c = this._config;
      e.sched.classList.toggle("show", chOff);
      e.warn.classList.toggle("show", b.lowP || b.highP);
      e.warnText.textContent = b.lowP ? tr("Low CH pressure: {p} bar (min {min})", { p: fmt(b.p), min: fmt(c.pressure_min) }) : b.highP ? tr("High CH pressure: {p} bar (max {max})", { p: fmt(b.p), max: fmt(c.pressure_max) }) : "";
    }
    _updateCardClasses(b, coldIcon) {
      const cls = this._el.card.classList;
      cls.toggle("burning", b.heating);
      cls.toggle("dhw", b.dhw);
      cls.toggle("pumping", b.pumping);
      cls.toggle("alert", b.lowP || b.highP);
      cls.toggle("offline", b.offline);
      cls.toggle("fault", b.fault);
      cls.toggle("flowhead", this._flowHead);
      cls.toggle("coldwater", coldIcon);
    }
  };
  for (const part of [
    RowsMixin,
    ShadowMixin,
    LearningMixin,
    BoilerMixin,
    TodayMixin,
    PresetsMixin,
    ScheduleEditorMixin,
    ScheduleDragMixin,
    ScheduleListMixin,
    DialogsMixin
  ]) {
    for (const [key, value] of Object.entries(part)) {
      Object.defineProperty(HeatingControlCard.prototype, key, { value, writable: true, configurable: true });
    }
  }

  // src/editor.js
  var SCHEMA = [
    { name: "title", selector: { text: {} } },
    { name: "thermostats", selector: { entity: { domain: "climate", multiple: true } } },
    { name: "show_off", selector: { boolean: {} } },
    { name: "boiler", selector: { entity: { domain: "binary_sensor" } } },
    { name: "hot_water", selector: { entity: { domain: "binary_sensor" } } },
    { name: "flame", selector: { entity: { domain: "binary_sensor" } } },
    { name: "modulation", selector: { entity: { domain: "sensor" } } },
    { name: "ch_enabled", selector: { entity: { domain: ["switch", "input_boolean"] } } },
    { name: "pressure", selector: { entity: { domain: "sensor" } } },
    { name: "fault", selector: { entity: { domain: "binary_sensor" } } },
    { name: "water_flow", selector: { entity: { domain: "sensor" } } },
    { name: "flow_temp", selector: { entity: { domain: "sensor" } } },
    { name: "return_temp", selector: { entity: { domain: "sensor" } } },
    { name: "flow_setpoint", selector: { entity: { domain: ["number", "sensor", "input_number"] } } },
    { name: "history_hours", selector: { number: { min: 0, max: 168, step: 1, mode: "box", unit_of_measurement: "h" } } },
    {
      type: "expandable",
      name: "colors",
      title: trMark("Colors"),
      schema: [
        {
          type: "grid",
          name: "",
          schema: Object.keys(COLORS).map((k) => ({ name: k, label: COLOR_LABELS[k], selector: { text: {} } }))
        }
      ]
    },
    {
      type: "grid",
      name: "",
      schema: [
        {
          name: "pressure_min",
          selector: { number: { min: 0, max: 3, step: 0.1, mode: "box", unit_of_measurement: "bar" } }
        },
        {
          name: "pressure_max",
          selector: { number: { min: 0, max: 4, step: 0.1, mode: "box", unit_of_measurement: "bar" } }
        },
        { name: "step", selector: { number: { min: 0.1, max: 1, step: 0.1, mode: "box", unit_of_measurement: "°" } } }
      ]
    }
  ];
  var LABELS = {
    title: trMark("Title"),
    thermostats: trMark("Rooms (empty: all rooms of Cloudless Multiroom Thermostat)"),
    show_off: trMark("Show rooms that are off"),
    boiler: trMark("Central heating active"),
    hot_water: trMark("Hot water active"),
    flame: trMark("Flame on"),
    modulation: trMark("Relative modulation level"),
    ch_enabled: trMark("Central heating enabled"),
    pressure: trMark("CH water pressure"),
    fault: trMark("Boiler fault indication"),
    water_flow: trMark("Water flow (L/min, optional)"),
    flow_temp: trMark("Flow water temperature (Boiler view)"),
    return_temp: trMark("Return water temperature (Boiler view)"),
    flow_setpoint: trMark("Flow setpoint (Boiler view, optional)"),
    history_hours: trMark("Boiler view: hours of history (0: no Boiler view)"),
    pressure_min: trMark("Low pressure threshold"),
    pressure_max: trMark("High pressure threshold"),
    step: trMark("Setpoint step")
  };
  async function loadHaForm() {
    if (customElements.get("ha-form")) return;
    const helpers = await window.loadCardHelpers?.();
    if (!helpers) return;
    const card = await helpers.createCardElement({ type: "entities", entities: [] });
    await card.constructor.getConfigElement();
  }
  var HeatingControlCardEditor = class extends HTMLElement {
    setConfig(config) {
      this._config = config;
      this._render();
    }
    set hass(hass) {
      this._hass = hass;
      if (setLanguage(hass && hass.language) && this._form) this._form.schema = this._schema();
      this._render();
    }
    async connectedCallback() {
      await loadHaForm();
      this._render();
    }
    // The form's schema with the section titles in the card's language.
    _schema() {
      return SCHEMA.map((item) => item.title ? { ...item, title: tr(item.title) } : item);
    }
    _render() {
      if (!this._hass || !this._config || !customElements.get("ha-form")) return;
      if (!this._form) {
        this._form = document.createElement("ha-form");
        this._form.schema = this._schema();
        this._form.computeLabel = (s) => tr(s.label || LABELS[s.name] || s.name);
        this._form.addEventListener("value-changed", (ev) => {
          ev.stopPropagation();
          const cfg = { ...ev.detail.value };
          if (Array.isArray(cfg.thermostats) && !cfg.thermostats.length) delete cfg.thermostats;
          if (cfg.colors) {
            const col = Object.fromEntries(Object.entries(cfg.colors).filter(([, v]) => v !== "" && v != null));
            if (Object.keys(col).length) cfg.colors = col;
            else delete cfg.colors;
          }
          this._config = cfg;
          this.dispatchEvent(
            new CustomEvent("config-changed", {
              detail: { config: this._config },
              bubbles: true,
              composed: true
            })
          );
        });
        this.appendChild(this._form);
      }
      this._form.hass = this._hass;
      const data = { ...this._config };
      if (Array.isArray(data.thermostats))
        data.thermostats = data.thermostats.map((t) => typeof t === "string" ? t : t.entity);
      this._form.data = data;
    }
  };

  // src/overview-model.js
  var BATTERY_LOW = 20;
  function deviceIndex(entities) {
    const out = {};
    Object.keys(entities || {}).forEach((id) => {
      const dev = entities[id].device_id;
      if (dev) (out[dev] = out[dev] || []).push(id);
    });
    return out;
  }
  function shortName(state, id, roomLabel) {
    const name = state && state.attributes.friendly_name || id;
    if (!roomLabel || !name.toLowerCase().startsWith(`${roomLabel.toLowerCase()} `)) return name;
    const rest = name.slice(roomLabel.length + 1).trim();
    return rest ? rest.charAt(0).toUpperCase() + rest.slice(1) : name;
  }
  function valveOf(valve) {
    const pct = valve?.position ?? null;
    return { pct: pct === null ? null : Math.round(pct), open: valve?.open ?? null };
  }
  function lowBattery(attrs, siblings, state) {
    const own = num(attrs.battery ?? attrs.battery_level);
    if (own !== null) return own <= BATTERY_LOW ? own : null;
    let low = null;
    siblings.forEach((id) => {
      const s = state(id);
      if (!s || s.attributes.device_class !== "battery") return;
      const v = id.startsWith("binary_sensor.") ? s.state === "on" ? 0 : null : num(s.state);
      if (v !== null && v <= BATTERY_LOW && (low === null || v > low)) low = v;
    });
    return low;
  }
  function roomDevices(devices, valves, roomLabel, hub) {
    const d = devices || {};
    const siblings = (id) => {
      const ent = (hub.entities || {})[id];
      return ent && hub.index[ent.device_id] || [];
    };
    const base = (id) => {
      const s = hub.state(id);
      const attrs = s ? s.attributes : {};
      return {
        id,
        name: shortName(s, id, roomLabel),
        gone: !s || isBad(s),
        battery: lowBattery(attrs, siblings(id), hub.state)
      };
    };
    const onOff = (id) => {
      const x = base(id);
      return { ...x, on: x.gone ? null : hub.state(id).state === "on" };
    };
    return {
      sensor: d.sensor ? { ...base(d.sensor), temp: num((hub.state(d.sensor) || {}).state) } : null,
      trvs: (d.trvs || []).map((id) => ({ ...base(id), ...valveOf(valves?.[id]) })),
      windows: (d.windows || []).map(onOff),
      pump: d.pump ? onOff(d.pump) : null
    };
  }
  function repeatsReading(sensor, shown) {
    if (!sensor || sensor.gone || sensor.battery !== null || sensor.temp === null) return false;
    return fmt(sensor.temp) === fmt(shown);
  }
  function waterFlows(devs, b) {
    if (b.fault || !(b.heating || b.pumping)) return false;
    if (devs.pump) return devs.pump.on !== false;
    return !devs.trvs.length || devs.trvs.some((t) => t.open !== false);
  }
  var KINDS = {
    "Heating along": "along",
    "Pumping along": "along",
    "Waits to heat along": "waiting",
    "Calls for heat": "calls",
    Reached: "reached",
    "No reading": "unread",
    Off: "off",
    Unavailable: "off"
  };
  function badgeOf(st, ctx) {
    const { role } = rowRole(st, ctx);
    if (role === "Heating" || role === "Pumping") return { kind: "winner", text: tr("Drives the boiler") };
    return { kind: KINDS[role] || "paused", text: tr(role) };
  }
  var asksForHeat = (a) => a.role === "winner" || a.role === "calls_for_heat" || a.role === "passenger" && a.drives_heat_source !== false;
  function gapOf(a) {
    const target = num(a.temperature);
    const cur = num(a.current_temperature);
    return target === null || cur === null ? null : Math.round((target - cur) * 10) / 10;
  }
  var byHand = (p) => p.until ? tr("Changed by hand, until {time}.", { time: hhmm(p.until) }) : tr("Changed by hand, until you change it.");
  function lostWarning(rooms) {
    const kinds = [
      ["trv", trMark("No room sensor reading in {rooms}: holding Eco on the valve's temperature.")],
      ["off", trMark("No temperature at all in {rooms}: shut down, without frost protection.")],
      ["open", trMark("No room sensor reading in {rooms}.")]
    ];
    return kinds.map(([kind, text]) => {
      const names = rooms.filter((r) => r.lost === kind).map((r) => r.label);
      return names.length ? tr(text, { rooms: names.join(", ") }) : "";
    }).filter(Boolean).join(" ");
  }
  var REASONS = {
    bypass: () => tr("Bypass: this room is always open."),
    sensor_lost: (p) => tr("The room sensor has no reading: it holds {temp} on the valve's temperature, so it may end up cooler.", {
      temp: degrees(p.eco_temperature)
    }),
    no_temperature: () => tr("There is no temperature at all, so the room is shut down, without frost protection."),
    off: () => tr("The room is switched off."),
    window: () => tr("A window or door is open, so this room pauses."),
    paused: () => tr("Paused by hand."),
    away: () => tr("Everyone is away, so this room pauses."),
    preset_off: () => tr("Its preset means off in this room."),
    frost_guard: (p) => tr("Off, but it heats to {temp} against frost.", { temp: degrees(p.off_temperature) }),
    away_eco: (p) => tr("Everyone is away: lowered to {temp}.", { temp: degrees(p.eco_temperature) }),
    override: byHand,
    manual: byHand,
    sun_assist: () => tr("Waits for the sun before it warms up."),
    comfort_time: (p) => tr("Started early, to be warm at {time}.", { time: hhmm(p.at) }),
    schedule: (p, preset) => p.next_change ? tr("{preset} from the schedule, until {time}.", { preset, time: hhmm(p.next_change) }) : tr("{preset} from the schedule.", { preset }),
    scheduling_off: () => tr("Scheduling is off: the temperature you set."),
    no_schedule: () => tr("No schedule yet: the temperature without a schedule."),
    suspended: () => tr("Schedules are suspended: the temperature without a schedule."),
    schedules_blocked: () => tr("The schedules can't be read: the temperature without a schedule.")
  };
  function targetWhy(a, P) {
    const d = a.decision;
    if (!d || !REASONS[d.reason]) return "";
    const preset = P[d.preset] && P[d.preset].name || tr("Target");
    return REASONS[d.reason](d.params || {}, preset);
  }
  var NEED_WHY = {
    winner: trMark("It needs the most heat, so it drives the boiler."),
    calls: trMark("Below target, so it asks for heat."),
    along: trMark("It warms along while another room drives the boiler."),
    waiting: trMark("Below target, but it never starts the boiler: it waits until another room heats."),
    reached: trMark("Warm enough: it asks for nothing."),
    unread: trMark("Its temperature is unknown, so it asks for nothing until there is a reading."),
    paused: trMark("While paused it asks for nothing."),
    off: trMark("While off it asks for nothing.")
  };
  var needWhy = (v) => tr(NEED_WHY[v.isOff ? "off" : v.kind]);
  function needStep(v) {
    const stopped = v.kind === "paused" || v.kind === "off";
    const d = v.gap;
    const value = stopped || d === null ? "—" : d > 0 ? tr("{n}° short", { n: d.toFixed(1) }) : d < 0 ? tr("{n}° above", { n: (-d).toFixed(1) }) : tr("At target");
    return { value, why: needWhy(v) };
  }
  function requestStep(f) {
    const whole = (x) => num(x) === null ? "–" : num(x).toFixed(0);
    const rank = f.sets_the_flow ? tr("The highest request, so it sets the water temperature.") : tr("Another room asks for warmer water.");
    const split = tr("{p}° for the gap now, {i}° built up while short.", { p: whole(f.p), i: whole(f.i) });
    return { value: `${Math.round(num(f.request))}°`, why: `${rank} ${split}` };
  }
  function askStep(v) {
    const f = v.a.flow;
    if (f && num(f.request) > 0) return requestStep(f);
    if (!v.asks || f) return { value: "—", why: tr("Asks for no water now.") };
    return {
      value: tr("Heat"),
      why: v.onOff ? tr("The heat source only knows on and off.") : tr("The boiler's thermostat works out how warm the water must be.")
    };
  }
  function dryWhy(v, b) {
    if (b.offline) return tr("The boiler's status is unknown.");
    if (b.dhw) return tr("The boiler makes hot water first.");
    if (b.fault || !(b.heating || b.pumping)) return tr("The boiler isn't running for the rooms.");
    return v.devs.pump ? tr("The floor pump is off.") : tr("Every valve in this room is closed.");
  }
  function waterStep(v, b, water) {
    if (!v.flows) return { value: tr("None"), why: dryWhy(v, b), dim: true };
    if (water.flow === null) return { value: tr("Flows"), why: tr("No sensor for the water temperature.") };
    const back = water.ret === null ? "" : ` → ${Math.round(water.ret)}°`;
    return {
      value: `${Math.round(water.flow)}°${back}`,
      why: tr("Measured at the boiler: every room gets the same water.")
    };
  }
  function roomSteps(v, b, water, P) {
    return [
      { label: tr("Target"), value: v.isOff ? tr("Off") : degrees(v.a.temperature), why: targetWhy(v.a, P) },
      { label: tr("Need"), hot: v.kind === "winner", ...needStep(v) },
      { label: tr("Asks for water"), dim: !v.asks, ...askStep(v) },
      { label: tr("Water in → out"), ...waterStep(v, b, water) }
    ];
  }
  function roomStory(v, b, water, P) {
    const now = num(v.a.current_temperature);
    const names = { room: v.label, now: degrees(now), target: degrees(v.a.temperature) };
    const off = now === null ? trMark("{room} is off.") : trMark("{room} is {now} and off.");
    const on = now === null ? trMark("{room} has no temperature reading; its target is {target}.") : trMark("{room} is {now} and its target is {target}.");
    const out = [tr(v.isOff ? off : on, names)];
    if (!v.isOff) out.push(targetWhy(v.a, P));
    if (v.kind !== "off") out.push(needWhy(v));
    const ask = v.a.flow && num(v.a.flow.request);
    if (ask > 0) out.push(tr("It asks for water of {n}°.", { n: Math.round(ask) }));
    if (!v.flows) out.push(dryWhy(v, b));
    else if (water.flow !== null)
      out.push(tr("The boiler sends water of {n}° through its heaters.", { n: Math.round(water.flow) }));
    else out.push(tr("Warm water flows through its heaters."));
    return out.filter(Boolean).join(" ");
  }
  function readinessOf(attrs, device, label) {
    const rooms = attrs && attrs.rooms || [];
    const ids = (device && device.identifiers || []).filter((x) => x[0] === INTEGRATION).map((x) => x[1]);
    return rooms.find((r) => ids.includes(r.room_id)) || rooms.find((r) => r.room === label) || null;
  }
  var VERDICTS = {
    ready: trMark("Ready: stays warm with water of {flow}°."),
    ready_at_higher_flow: trMark("Needs water of {ready}°. A heat pump works best at 45° or lower."),
    radiator_too_small: trMark("Radiator too small for water of 45°: it would need {factor} times the output.")
  };
  var HOTTER = trMark("Needs water of more than 70°. A heat pump works best at 45° or lower.");
  function readinessLines(r) {
    if (!r || !VERDICTS[r.verdict]) return [tr("Not enough measurements yet.")];
    const verdict = r.verdict === "ready_at_higher_flow" && num(r.ready_at) === null ? HOTTER : VERDICTS[r.verdict];
    const out = [
      tr(verdict, { flow: Math.round(r.hold_flow), ready: num(r.ready_at), factor: num(r.radiator_factor)?.toFixed(1) })
    ];
    if (r.verdict === "radiator_too_small")
      out.push(tr("A bigger radiator, a fan on the radiator or better insulation helps."));
    if (!r.cold_tested) out.push(tr("An estimate: not tested below 0° outside yet."));
    return out;
  }

  // src/overview-pid.js
  var GAINS = [
    ["kp", "Kp", trMark("How hard it heats for each degree a room is short")],
    ["ki", "Ki", trMark("How fast it adds heat while a room stays short")],
    ["kd", "Kd", trMark("How much it holds back while a room warms up fast")]
  ];
  function pidGains(known, stateOf) {
    return GAINS.flatMap(([key, name, why]) => {
      const s = known[key] && stateOf(known[key]);
      const value = s ? num(s.state) : null;
      if (value === null) return [];
      return [{ id: known[key], name, why, value, min: num(s.attributes.min), max: num(s.attributes.max) }];
    });
  }
  function pidHtml(gains, edit) {
    const rows = gains.map((g) => {
      const range = g.min === null || g.max === null ? "" : tr("{min} to {max}", { min: g.min, max: g.max });
      return `<label class="opid"><span><b>${esc(g.name)}</b><small>${esc(tr(g.why))}</small></span>
        <span><input type="number" step="any" inputmode="decimal" data-id="${esc(g.id)}" value="${esc(g.value)}"${edit ? "" : " disabled"}><small>${esc(range)}</small></span></label>`;
    }).join("");
    const note = `<div class="hint">${esc(tr("These set how the boiler reacts for the whole house. Change one at a time, a little, and watch a few warm-ups before the next."))}</div>`;
    return `${rows}${note}<div class="dbtns"><button class="btn cancel">${esc(edit ? tr("Cancel") : tr("Close"))}</button>${edit ? `<button class="btn primary save">${esc(tr("Save"))}</button>` : ""}</div>`;
  }
  function pidChanges(gains, typed) {
    const out = gains.map((g) => ({ g, value: num(typed(g.id)) }));
    const wrong = ({ g, value }) => value === null || value < (g.min ?? -Infinity) || value > (g.max ?? Infinity);
    if (out.some(wrong)) return null;
    return out.filter(({ g, value }) => value !== g.value).map(({ g, value }) => ({ id: g.id, value }));
  }

  // src/overview-house.js
  var BOILER = "";
  var LAYOUTS = ["house", "tiles"];
  var NARROW = 700;
  var WIDE_AGAIN = 960;
  var MIN_CELL = 250;
  var WIDE_CELL = 470;
  var GAP = 8;
  var SIDES = { wide: 96, narrow: 66 };
  var SLOPE = 0.12;
  function floorOfEntity(hass, id) {
    const { entities = {}, devices = {}, areas = {}, floors = {} } = hass;
    const ent = entities[id] || {};
    const device = devices[ent.device_id] || {};
    const area = areas[ent.area_id || device.area_id] || {};
    return floors[area.floor_id] ? area.floor_id : null;
  }
  function floorOf(hass, ids) {
    for (const id of ids) {
      const floor = id && floorOfEntity(hass, id);
      if (floor) return floor;
    }
    return null;
  }
  var roomEntities = (id, devices) => {
    const d = devices || {};
    return [id, d.sensor, ...d.trvs || [], ...d.windows || []];
  };
  function sortFloors(floors) {
    const leveled = floors.every((f) => num(f.level) !== null);
    return leveled ? [...floors].sort((a, b) => b.level - a.level) : floors;
  }
  function boilerFloor(floors) {
    const above = floors.filter((f) => !(f.level < 0));
    return above[above.length - 1] || floors[0];
  }
  function placeRooms(rooms, boiler, registry) {
    const used = new Set(rooms.map((r) => r.floor).filter(Boolean));
    if (!used.size)
      return { floors: [{ id: "", name: "", level: 0, cells: [BOILER, ...rooms.map((r) => r.entity)] }], loose: [] };
    if (boiler) used.add(boiler);
    const known = Object.keys(registry).filter((id) => used.has(id));
    const floors = sortFloors(known.map((id) => registry[id])).map((f) => ({
      id: f.floor_id,
      name: f.name,
      level: num(f.level) ?? 0,
      cells: rooms.filter((r) => r.floor === f.floor_id).map((r) => r.entity)
    }));
    const home = floors.find((f) => f.id === boiler) || boilerFloor(floors);
    home.cells.unshift(BOILER);
    return { floors, loose: rooms.filter((r) => !r.floor).map((r) => r.entity) };
  }
  function splitRows(cells, columns) {
    const count = Math.ceil(cells.length / columns);
    const out = [];
    for (let i = 0, at = 0; i < count; i++) {
      const n = Math.ceil((cells.length - at) / (count - i));
      out.push(cells.slice(at, at + n));
      at += n;
    }
    return out;
  }
  var cellWidth = (room, n) => (room - GAP * (n - 1)) / n;
  function housePlan(placed, width) {
    const { floors, loose } = placed;
    const narrow = width < NARROW;
    const room = width - (narrow ? SIDES.narrow : SIDES.wide);
    const columns = narrow ? 1 : Math.max(1, Math.floor((room + GAP) / (MIN_CELL + GAP)));
    const rows = [];
    floors.forEach((f, i) => {
      const under = width * (1 - 2 * SLOPE) - SIDES.wide / 2;
      const loft = !narrow && !i && floors.length > 1 && f.cells.length <= 2 && under >= MIN_CELL * f.cells.length;
      splitRows(f.cells, columns).forEach(
        (cells, k, all) => rows.push({
          name: k ? "" : f.name,
          cells,
          wide: cellWidth(loft ? under : room, cells.length) >= WIDE_CELL,
          loft,
          below: f.level < 0,
          last: k === all.length - 1
        })
      );
    });
    const looseWide = !narrow && cellWidth(width, Math.min(columns, loose.length)) >= WIDE_CELL;
    return { rows, loose, looseWide, narrow, floors: !!floors[0].id };
  }
  var phoneWide = (width, was) => width < (was ? WIDE_AGAIN : NARROW);
  function pickLayout(chosen, setting, hasFloors, phone) {
    const own = LAYOUTS.includes(setting) ? setting : null;
    if (chosen && LAYOUTS.includes(chosen.layout) && chosen.setting === own) return chosen.layout;
    return own || (hasFloors && !phone ? "house" : "tiles");
  }

  // src/overview-pipes.js
  var THICK = 5;
  var APART = 9;
  var HOUSE = { shaft: 26, slab: 4, up: 28 };
  var TILES = { shaft: 4, above: 30, top: 8, under: 36, column: 250, gap: 18, strip: 30 };
  var HEATER = { width: 62, height: 24, into: 4, stub: 12, gap: 8, side: 14, min: 22 };
  var PALE_SUPPLY = 25;
  var DEEP_SUPPLY = 45;
  var DEEP_RETURN = 20;
  var PALE_RETURN = 40;
  var NO_SENSOR = 50;
  function waterShade(kind, temp) {
    if (temp === null) return NO_SENSOR;
    const [pale, deep] = kind === "supply" ? [PALE_SUPPLY, DEEP_SUPPLY] : [PALE_RETURN, DEEP_RETURN];
    const part = (temp - pale) / (deep - pale);
    return Math.round(Math.max(0, Math.min(1, part)) * 20) * 5;
  }
  function along(dir, at, from, points) {
    const out = [];
    for (const side of [-1, 1]) {
      const far = (list) => list.reduce((a, p) => (p.at - a.at) * side > 0 ? p : a, from);
      const wet = far(points.filter((p) => p.on));
      const end = far(points);
      const add = (a, b, on) => {
        if (a === b) return;
        const [low, high] = side > 0 ? [a, b] : [b, a];
        out.push({ dir, at, start: low.at, size: high.at - low.at + (high.edge ? 0 : THICK), on, away: side > 0 });
      };
      add(from, wet, true);
      add(wet, end, false);
    }
    return out;
  }
  function route(places, flows, shift) {
    const { boiler, shaft, rows } = places;
    const wetRow = (row) => row.heaters.some(flows);
    const others = rows.filter((row, i) => i !== boiler.row && row.heaters.length);
    const source = rows[boiler.row].y + shift;
    const side = boiler.from === null;
    const out = [];
    if (!side)
      out.push(...along("v", boiler.x + shift, { at: boiler.from, edge: true }, [{ at: source, on: rows.some(wetRow) }]));
    const main = (row, from, more = []) => {
      const ends = row.heaters.map((h) => ({ at: h.x + shift, on: flows(h) }));
      out.push(...along("h", row.y + shift, from, [...ends, ...more]));
      row.heaters.forEach(
        (h) => out.push(...along("v", h.x + shift, { at: row.y + shift }, [{ at: h.end, edge: true, on: flows(h) }]))
      );
    };
    const joint = { at: shaft + shift };
    const start = side ? { at: boiler.x, edge: true } : { at: boiler.x + shift };
    main(rows[boiler.row], start, others.length ? [{ ...joint, on: others.some(wetRow) }] : []);
    out.push(
      ...along(
        "v",
        shaft + shift,
        { at: source },
        others.map((row) => ({ at: row.y + shift, on: wetRow(row) }))
      )
    );
    others.forEach((row) => main(row, joint));
    return out;
  }
  var order = (p) => (p.on ? 2 : 0) + (p.kind === "supply" ? 1 : 0);
  function pipePieces(places, flows) {
    const supply = route(places, flows, 0).map((p) => ({ ...p, kind: "supply", back: !p.away }));
    const back = route(places, flows, APART).map((p) => ({ ...p, kind: "return", back: p.away }));
    return [...supply, ...back].sort((a, b) => order(a) - order(b));
  }
  var px = (n) => `${fmt(n, 0)}px`;
  function pieceHtml(p) {
    const [left, top] = p.dir === "h" ? [p.start, p.at] : [p.at, p.start];
    const cls = `${p.kind} ${p.dir}${p.on ? " on" : ""}${p.back ? " back" : ""}`;
    return `<i class="${esc(cls)}" style="left:${esc(px(left))};top:${esc(px(top))};${p.dir === "h" ? "width" : "height"}:${esc(px(p.size))}"></i>`;
  }
  var RADIATOR = "M4 3h7v17H4zM14 3h7v17h-7zM24 3h7v17h-7zM34 3h7v17h-7zM44 3h7v17h-7zM2 6h54v2.5H2zM2 14.5h54V17H2z";
  var FLOOR_LOOP = "M2 20H58M3 13q5-8 10 0t10 0t10 0t10 0t10 0";
  function heatersOf(view) {
    const { trvs, pump } = view.devs;
    if (pump || !trvs.length) return [{ on: view.flows, loop: !!pump }];
    return trvs.map((t) => ({ on: view.flows && t.open !== false, loop: false }));
  }
  function heaterHtml(h, { on, loop }) {
    const cls = `oheater${loop ? " loop" : ""}${on ? " on" : ""}`;
    return `<svg class="${esc(cls)}" viewBox="0 0 62 24" preserveAspectRatio="none" style="left:${esc(px(h.left))};top:${esc(px(h.top))};width:${esc(px(h.width))}"><path d="${esc(loop ? FLOOR_LOOP : RADIATOR)}"></path></svg>`;
  }
  function pipesHtml(places, views, labels) {
    const all = new Map([...views].map(([id, v]) => [id, heatersOf(v)]));
    const heater = (h) => all.get(h.room)[h.i];
    const out = pipePieces(places, (h) => heater(h).on).map(pieceHtml);
    places.rows.forEach((row) => row.heaters.forEach((h) => out.push(heaterHtml(h, heater(h)))));
    const label = (text, y) => out.push(`<span style="left:${esc(px(places.label.x))};top:${esc(px(y))}">${esc(text)}</span>`);
    if (places.label && labels.supply) label(labels.supply, places.label.y - 17);
    if (places.label && labels.back) label(labels.back, places.label.y + APART + THICK);
    return out.join("");
  }
  function placer(box) {
    const o = box.getBoundingClientRect();
    return (el) => {
      const r = el.getBoundingClientRect();
      return { left: r.left - o.left, right: r.right - o.left, top: r.top - o.top, bottom: r.bottom - o.top };
    };
  }
  function heaterPlaces(room, count, t, top, end, right) {
    const { width: full, gap, side, min } = HEATER;
    const space = t.right - t.left - 2 * side + gap;
    const n = Math.max(1, Math.min(count, Math.floor(space / (min + gap))));
    const width = Math.max(min, Math.min(full, Math.floor(space / n) - gap));
    const first = right ? t.right - side - n * (width + gap) + gap : t.left + side;
    const stub = Math.min(HEATER.stub, (width - APART - THICK) / 2);
    return Array.from({ length: n }, (_, i) => {
      const left = first + i * (width + gap);
      return { room, i, left, top, width, x: left + stub, end };
    });
  }
  function housePlaces(box, plan, boilerId, tiles, counts, boilerState) {
    const place = placer(box);
    const slabs = [...box.querySelectorAll(".oslab")];
    const floor = box.querySelector(".ofloor");
    const rows = plan.rows.map((row, i) => ({
      y: place(slabs[i]).top + HOUSE.slab,
      heaters: row.cells.filter((id) => id !== boilerId).flatMap((id) => {
        const t = place(tiles.get(id));
        const top = t.bottom - HOUSE.up;
        return heaterPlaces(id, counts.get(id), t, top, top + HEATER.height - HEATER.into, true);
      })
    }));
    const b = place(boilerState);
    return {
      boiler: {
        row: plan.rows.findIndex((row) => row.cells.includes(boilerId)),
        x: (b.left + b.right - APART - THICK) / 2,
        from: b.bottom + 4
      },
      shaft: place(floor).left + floor.clientLeft + HOUSE.shaft,
      rows,
      label: null
    };
  }
  var oneColumn = (roomsBox) => roomsBox.clientWidth - TILES.strip < 2 * TILES.column + TILES.gap;
  function tilePlaces(box, roomsBox, tiles, counts, boiler, single) {
    const place = placer(box);
    const rows = [];
    let top = null;
    tiles.forEach((el, id) => {
      const t = place(el);
      if (top === null || Math.abs(t.top - top) > 1)
        rows.push({ y: t.top + (single ? TILES.under : -TILES.above), heaters: [] });
      top = t.top;
      const y = t.top + TILES.top;
      const end = y + (single ? HEATER.height - HEATER.into : HEATER.into);
      rows[rows.length - 1].heaters.push(...heaterPlaces(id, counts.get(id), t, y, end, false));
    });
    const first = rows[0].heaters.filter((h) => h.room === rows[0].heaters[0].room);
    const b = place(boiler);
    const r = place(roomsBox);
    const shaft = r.left + TILES.shaft;
    const stacked = b.bottom <= r.top;
    return {
      boiler: { row: 0, x: stacked ? shaft : b.right, from: stacked ? b.bottom : null },
      shaft,
      rows,
      // Next to the pipes of the first tile
      label: single ? null : { x: first[first.length - 1].x + 24, y: rows[0].y }
    };
  }

  // src/overview-style.js
  var OVERVIEW_STYLE = `${STYLE}
  :host { display: block; --ov-along: color-mix(in srgb, var(--hc-heat) 65%, transparent); --ov-line: var(--divider-color, rgba(127,127,127,.3)); --ov-pump: var(--info-color, #039be5); --ov-ok: var(--success-color, #43a047); --ov-warn: var(--warning-color, #ffa726);
    --ov-red: #dd1c0b; --ov-pink: #ffa48f; --ov-blue: #0f5fe0; --ov-sky: #8fd0ff; --ov-stripes: var(--secondary-text-color, #888); --ov-dry: color-mix(in srgb, var(--secondary-text-color, #888) 70%, var(--ha-card-background, var(--card-background-color, #fff))); }
  /* As a panel of its own (no dashboard around it) the card fills the screen */
  :host([panel]) { min-height: 100vh; box-sizing: border-box; padding: 12px; background: var(--primary-background-color); color: var(--primary-text-color); }
  ha-card.ov { padding: 20px 24px 24px; gap: 20px; font-size: 14px; line-height: 1.35; color: var(--primary-text-color); }
  .ov [data-e] { cursor: pointer; }
  .ov button:focus-visible { outline: 2px solid var(--hc-accent); outline-offset: 2px; }
  .omenu { display: none; width: 40px; height: 40px; border-radius: 50%; background: transparent; color: inherit; flex: none; }
  .omenu.show { display: flex; }
  .ohead { flex-wrap: wrap; gap: 12px 16px; }
  .ohead .icon { width: 56px; height: 56px; --mdc-icon-size: 28px; }
  .ohead .htext { flex: 1 1 180px; }
  .ohead .winner { font-size: 24px; }
  .ohead .sub { font-size: 14px; }
  .ofacts { display: flex; gap: 10px; flex-wrap: wrap; }
  .ofact { display: block; text-align: left; min-width: 92px; padding: 8px 12px; border-radius: 12px; background: var(--hc-soft); color: inherit; cursor: default; }
  .ofact b { display: block; font-size: 18px; font-variant-numeric: tabular-nums; }
  .ofact span { font-size: 12px; color: var(--secondary-text-color); }
  .ofact.bad { outline: 2px solid var(--hc-warn); }
  .ofact.bad b { color: var(--hc-warn); }

  .osys { position: relative; display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: 20px; align-items: start; }
  .oboiler { padding: 14px; border-radius: 14px; background: var(--hc-soft); border: 2px solid transparent; }
  .fault .oboiler { border-color: var(--hc-err); }
  .oboiler h2 { margin: 0 0 8px; font-size: 15px; display: flex; justify-content: space-between; gap: 8px; }
  .oboiler h2 span { font-weight: 400; color: var(--secondary-text-color); }
  .ostate { text-align: center; font-weight: 600; margin-top: 4px; color: var(--secondary-text-color); }
  .burning .ostate { color: var(--hc-fire); }
  .dhw .ostate { color: var(--hc-dhw); }
  .fault .ostate { color: var(--hc-err); }
  .omod { height: 8px; border-radius: 4px; background: var(--ov-line); overflow: hidden; margin: 8px 0 0; }
  .omod div { height: 100%; background: linear-gradient(90deg, #ff9800, var(--hc-fire)); }
  .oline { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin-top: 8px; font-size: 12px; color: var(--secondary-text-color); }
  .oline b { font-size: 14px; color: var(--primary-text-color); font-variant-numeric: tabular-nums; }
  .oline b.ok { color: var(--ov-ok); }
  .oline b.warn { color: var(--ov-warn); }
  .ohot { display: flex; align-items: center; gap: 6px; margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--ov-line); font-size: 13px; color: var(--secondary-text-color); --mdc-icon-size: 18px; }
  .dhw .ohot { color: var(--hc-dhw); }

  /* Flame: inline SVG moved by CSS (transform and opacity only, light enough for a wall tablet).
     --m is the modulation, 0 to 1: a bigger and livelier flame. Only an outline while the burner is off. */
  .oflame { height: 64px; display: flex; justify-content: center; align-items: flex-end; --m: .5; --c1: #ff5722; --c2: #ff9800; --c3: #ffe082; }
  .oflame.dhw { --c1: #ff9800; --c2: #ffc107; --c3: #fff3b0; }
  .oflame svg { width: 48px; height: 60px; overflow: visible; }
  .oflame .f { transform-box: fill-box; transform-origin: 50% 100%; transform: scaleY(calc(.55 + .45 * var(--m))) scaleX(calc(.8 + .2 * var(--m))); }
  .oflame .f1 { fill: var(--c1); animation: oflick1 calc(1.3s - .7s * var(--m)) ease-in-out infinite alternate; }
  .oflame .f2 { fill: var(--c2); animation: oflick2 calc(1s - .5s * var(--m)) ease-in-out infinite alternate; }
  .oflame .f3 { fill: var(--c3); animation: oflick3 calc(.8s - .4s * var(--m)) ease-in-out infinite alternate; }
  .oflame .glow { fill: var(--c2); filter: blur(8px); opacity: calc(.15 + .35 * var(--m)); }
  .oflame .out { display: none; fill: none; stroke: var(--secondary-text-color); opacity: .5; stroke-width: 1.5; stroke-dasharray: 3 3; }
  .oflame:not(.on) .f, .oflame:not(.on) .glow { display: none; }
  .oflame:not(.on) .out { display: inline; }
  @keyframes oflick1 {
    from { transform: scaleY(calc(.55 + .45 * var(--m))) scaleX(calc(.8 + .2 * var(--m))) skewX(-3deg); }
    to { transform: scaleY(calc(.62 + .46 * var(--m))) scaleX(calc(.74 + .2 * var(--m))) skewX(3deg); }
  }
  @keyframes oflick2 {
    from { transform: scaleY(calc(.55 + .45 * var(--m))) scaleX(calc(.8 + .2 * var(--m))) skewX(3deg); }
    to { transform: scaleY(calc(.48 + .4 * var(--m))) scaleX(calc(.86 + .2 * var(--m))) skewX(-4deg); }
  }
  @keyframes oflick3 {
    from { opacity: .85; transform: scaleY(calc(.5 + .4 * var(--m))) scaleX(calc(.8 + .2 * var(--m))); }
    to { opacity: 1; transform: scaleY(calc(.6 + .45 * var(--m))) scaleX(calc(.7 + .2 * var(--m))); }
  }
  /* Pump next to the flame: its wheel turns while the boiler pumps to the rooms, grey and still when not */
  .oburn { display: flex; justify-content: center; align-items: flex-end; gap: 18px; }
  .opump { width: 44px; height: 44px; margin-bottom: 6px; color: var(--secondary-text-color); opacity: .55; }
  .opump.on { color: var(--ov-pump); opacity: 1; }
  .opump svg { width: 100%; height: 100%; display: block; fill: none; stroke: currentColor; stroke-width: 3; stroke-linecap: round; }
  .opump .hub { fill: currentColor; stroke: none; }
  .opump.on .case { fill: color-mix(in srgb, var(--ov-pump) 15%, transparent); }
  .opump .wheel { transform-origin: 24px 24px; }
  .opump.on .wheel { animation: opump 1.6s linear infinite; }
  @keyframes opump { to { transform: rotate(360deg); } }
  @media (prefers-reduced-motion: reduce) { .oflame .f, .opump.on .wheel { animation: none; } }

  .ofact[data-act] { cursor: pointer; }
  .ofact[data-act]:hover { background: color-mix(in srgb, var(--primary-text-color) 12%, transparent); }
  .ofact ha-icon { --mdc-icon-size: 16px; margin-left: 6px; color: var(--secondary-text-color); }
  .opid { display: flex; justify-content: space-between; align-items: center; gap: 14px; }
  .opid > span { display: flex; flex-direction: column; gap: 2px; }
  .opid small { font-size: 12px; color: var(--secondary-text-color); }
  .opid input { width: 110px; height: 44px; box-sizing: border-box; font: inherit; font-size: 16px; text-align: right; background: var(--hc-soft); color: inherit; border: 1px solid transparent; border-radius: 10px; padding: 0 10px; }
  .opid input:focus { border-color: var(--hc-accent); outline: none; }
  .btn:disabled { opacity: .5; cursor: default; }

  .orooms { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(250px, 100%), 1fr)); gap: 18px; align-items: start; }
  .otile { padding: 12px 14px; border-radius: 14px; background: var(--hc-soft); border: 2px solid transparent; cursor: pointer; min-width: 0; }
  .otile.k-winner { border-color: var(--hc-fire); }
  .otile.k-along { border: 2px dashed var(--ov-along); }
  .otile.k-paused { opacity: .75; }
  .otile.k-off { opacity: .55; }
  /* A failed room sensor (#529): the tile blinks, or keeps a steady amber edge with reduced motion */
  .otile.lost { border: 2px solid var(--ov-warn); animation: olost 1s ease-in-out infinite alternate; }
  @keyframes olost { to { border-color: transparent; background: color-mix(in srgb, var(--ov-warn) 25%, var(--hc-soft)); } }
  @media (prefers-reduced-motion: reduce) { .otile.lost { animation: none; } }
  .osign { flex: none; color: var(--ov-warn); --mdc-icon-size: 18px; }
  .osign + .oname { margin-right: auto; }
  .oth { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .oname { display: block; min-width: 0; background: none; color: inherit; font-size: 16px; font-weight: 600; text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .obadge { flex: none; max-width: 60%; font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 10px; background: var(--ov-line); color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .obadge.k-winner { background: var(--hc-fire); color: #111; }
  .obadge.k-along { background: color-mix(in srgb, var(--hc-heat) 25%, transparent); }
  .obadge.k-reached { background: color-mix(in srgb, var(--ov-ok) 25%, transparent); }
  .obadge.k-unread { background: var(--ov-warn); color: #111; }
  .obadge.k-paused { background: color-mix(in srgb, var(--ov-warn) 25%, transparent); }
  .otemps { justify-content: flex-start; align-items: baseline; gap: 8px; margin: 4px 0 2px -6px; padding: 2px 6px; border-radius: 8px; background: none; color: inherit; font-variant-numeric: tabular-nums; }
  .otemps:hover { background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); }
  .otemps b { font-size: 30px; font-weight: 600; }
  .otemps span { font-size: 16px; color: var(--secondary-text-color); }
  .ogap { height: 4px; border-radius: 2px; margin: 4px 0 8px; background: var(--ov-line); overflow: hidden; }
  .ogap div { height: 100%; background: var(--hc-fire); }
  .owhy { min-height: 16px; margin-bottom: 8px; font-size: 12px; color: var(--secondary-text-color); }
  .odevs { display: grid; gap: 6px; }
  .otile .odevs { padding-top: 8px; border-top: 1px solid var(--ov-line); }
  .otile .odevs:empty { display: none; }
  .odev { display: grid; grid-template-columns: 20px minmax(0, 1fr) auto; align-items: center; gap: 6px; font-size: 13px; --mdc-icon-size: 16px; }
  .odev ha-icon { color: var(--secondary-text-color); }
  .odev .n { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .odev .v { display: flex; align-items: center; gap: 6px; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .odev .v.warn, .odev .low { color: var(--ov-warn); }
  .odev .low { font-size: 12px; margin-left: 4px; }
  .odev.miss { font-style: italic; color: var(--secondary-text-color); }
  .osets .odev { padding: 4px 6px; }
  .odev.oset { width: 100%; margin: 0; border: 0; border-radius: 8px; background: var(--hc-soft); color: inherit; font: inherit; font-size: 13px; text-align: left; cursor: pointer; }
  .odev.oset:hover { box-shadow: inset 0 0 0 1px var(--ov-line); }
  .odev.oset:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .ovalve { width: 54px; height: 6px; border-radius: 3px; background: var(--ov-line); overflow: hidden; }
  .ovalve div { height: 100%; background: var(--hc-fire); }
  .oreq { display: flex; justify-content: space-between; margin-top: 8px; font-size: 12px; color: var(--secondary-text-color); }
  .oreq b { color: var(--primary-text-color); }
  .oreq b.sets { color: var(--hc-fire); }

  /* Layout switch in the header */
  .olayout { width: 44px; height: 44px; flex: none; border-radius: 12px; background: var(--hc-soft); color: var(--secondary-text-color); }
  .olayout:hover { color: var(--primary-text-color); }

  /* Link to the documentation, under both layouts */
  .ohelp { align-self: flex-end; display: inline-flex; align-items: center; gap: 6px; min-height: 32px; font-size: 13px; color: var(--secondary-text-color); text-decoration: none; --mdc-icon-size: 18px; }
  .ohelp:hover { color: var(--primary-text-color); text-decoration: underline; }

  /* House layout (#479): a cross-section. Every row is a floor with a slab under it; more rows on one floor
     have no slab between them. The left strip (--shaft) holds the floor's name and is where the pipes go. */
  .osys.house { display: block; }
  .ohouse { --o-back: var(--ha-card-background, var(--card-background-color, #fff)); --wall: color-mix(in srgb, #9c7c66 70%, var(--o-back)); --slab: color-mix(in srgb, #8a6c58 75%, var(--o-back));
    --loft: color-mix(in srgb, #a0653c 10%, var(--o-back)); --roof: #a8503a; --roofin: color-mix(in srgb, var(--roof) 75%, #000);
    --side: 8px; --shaft: 44px; --slope: 12%; position: relative; margin: 0 14px; }
  .ofloor { position: relative; border: solid var(--wall); border-width: 0 var(--side); background: var(--loft); }
  .orow { display: grid; grid-template-columns: repeat(var(--n), minmax(0, 1fr)); gap: 8px; padding: 8px 8px 8px var(--shaft); }
  .oslab { height: 22px; background: var(--slab); }
  .oslab.inner { border: solid var(--wall); border-width: 0 var(--side); background: var(--loft); }
  .oground { height: 10px; margin: 0 -14px; border-radius: 3px; background: color-mix(in srgb, #6b9a55 70%, var(--o-back)); }
  .ofname { position: absolute; left: 6px; top: 10px; bottom: 10px; width: 16px; writing-mode: vertical-rl; transform: rotate(180deg); text-align: center; font-size: 11px; line-height: 16px; letter-spacing: .06em; text-transform: uppercase; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  /* Roof: shapes cut from boxes, so it follows any width and height by itself */
  .oroof { position: relative; height: 92px; margin: 0 -14px; }
  .oroof > i { position: absolute; display: block; }
  .oedge, .oinside, .otop { inset: 0; }
  .oedge { background: var(--roof); clip-path: polygon(0 100%, 0 calc(100% - 9px), 50% 8px, 100% calc(100% - 9px), 100% 100%); }
  .otop { background: var(--roofin); clip-path: polygon(60px 100%, 50% 20px, calc(100% - 60px) 100%); }
  .oinside { display: none; }
  .ochimney { left: 74%; top: 18px; width: 26px; height: 50px; background: var(--wall); border-top: 6px solid var(--slab); }
  .ochimney i { position: absolute; left: 8px; top: -18px; width: 10px; height: 10px; border-radius: 50%; background: var(--secondary-text-color); opacity: 0; }
  .burning .ochimney i, .dhw .ochimney i { animation: osmoke 4.5s linear infinite; }
  .ochimney i:nth-child(2) { animation-delay: 1.5s !important; }
  .ochimney i:nth-child(3) { animation-delay: 3s !important; }
  @keyframes osmoke { from { opacity: .4; } to { opacity: 0; transform: translate(12px, -22px) scale(1.5); } }
  /* One or two cells on the top floor: they sit under a sloped roof, which covers that floor too */
  .oupper { position: relative; }
  .sloped .oroof { position: static; height: 66px; }
  .sloped .oedge, .sloped .oinside, .sloped .otop { inset: 0 -14px; }
  .sloped .oedge { clip-path: polygon(0 100%, var(--slope) 58px, 50% 6px, calc(100% - var(--slope)) 58px, 100% 100%); }
  .sloped .oinside { display: block; background: var(--loft); clip-path: polygon(14px 100%, calc(var(--slope) + 7px) 67px, calc(100% - var(--slope) - 7px) 67px, calc(100% - 14px) 100%); }
  .sloped .otop { clip-path: polygon(calc(var(--slope) + 9px) 67px, 50% 17px, calc(100% - var(--slope) - 9px) 67px); }
  .ofloor.loft { border-color: transparent; background: none; }
  .loft .orow { padding-left: calc(var(--slope) + 26px); padding-right: calc(var(--slope) + 8px); }
  .loft .ofname { left: calc(var(--slope) + 2px); }

  /* Cells: the same tiles, as rooms */
  .ohouse .otile, .ohouse .oboiler { border-radius: 6px; }
  .ohouse .oboiler { border-color: var(--ov-line); }
  .fault .ohouse .oboiler { border-color: var(--hc-err); }
  .house .otile.flows { background: linear-gradient(0deg, color-mix(in srgb, var(--hc-fire) 14%, var(--hc-soft)), var(--hc-soft) 70%); }
  .wide .otile { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); grid-template-rows: repeat(4, auto) 1fr; column-gap: 40px; }
  .wide .otile > * { grid-column: 1; }
  .wide .otile .odevs { grid-column: 2; grid-row: 1 / 6; align-content: center; padding: 0 0 0 20px; margin-left: -20px; border-top: 0; border-left: 1px solid var(--ov-line); }
  .ohouse .oboiler { display: grid; grid-template-columns: auto minmax(0, 1fr); grid-template-rows: auto auto 1fr; column-gap: 20px; }
  .ohouse .oboiler h2 { grid-column: 1 / 3; }
  .ohouse #blines { grid-column: 2; grid-row: 2 / 4; display: grid; grid-template-columns: repeat(auto-fit, minmax(118px, 1fr)); gap: 6px 18px; align-content: start; }
  .ohouse #blines > * { margin: 0; }
  .ohouse .omod { grid-column: 1 / -1; }
  .ohouse .ohot { padding: 0; border: 0; }
  .oloose { margin-top: 16px; padding: 12px; border: 2px dashed var(--ov-line); border-radius: 12px; }
  .oloose p { display: flex; align-items: center; gap: 8px; margin: 0; font-size: 13px; color: var(--secondary-text-color); --mdc-icon-size: 18px; }
  .oloose .orooms:not(:empty) { margin-top: 10px; }
  .oloose .orooms.wide { grid-template-columns: repeat(auto-fit, minmax(470px, 1fr)); }
  /* The radiator's place at the bottom of a room, and the boiler's pipe under its state */
  .ohouse .otile { padding-bottom: 32px; }
  .ohouse .ostate { align-self: start; }
  .olink { display: inline; padding: 4px 0; background: none; color: var(--hc-accent); font-weight: 600; }
  .ohouse.narrow { --side: 5px; --shaft: 44px; margin: 0 6px; }
  .narrow .oground, .narrow .oroof { margin: 0 -6px; }
  .narrow .oroof { height: 72px; }
  .narrow .ofname { left: 4px; }
  @media (prefers-reduced-motion: reduce) { .burning .ochimney i, .dhw .ochimney i { animation: none; } }

  /* Pipes (#412), drawn over both layouts by overview-pipes.js. The stripes are a wider layer that only
     moves by transform inside its pipe, so nothing is painted again: light enough for a wall tablet. */
  ha-card.ov { --supply: color-mix(in srgb, var(--ov-red) var(--supply-deep, 50%), var(--ov-pink)); --return: color-mix(in srgb, var(--ov-blue) var(--return-deep, 50%), var(--ov-sky)); }
  .osys:not(.house) .orooms { padding: 46px 0 0 30px; row-gap: 48px; }
  .osys.single:not(.house) .orooms { padding-top: 0; row-gap: 18px; }
  .osys:not(.house) .otile { padding-top: 38px; }
  .osys.single:not(.house) .otile { padding-top: 58px; }
  .opipes { position: absolute; inset: 0; pointer-events: none; }
  .opipes > * { position: absolute; }
  .opipes i { overflow: hidden; border-radius: 2px; background: var(--ov-dry); }
  .opipes .h { height: 5px; }
  .opipes .v { width: 5px; }
  .opipes .on.supply { background: var(--supply); }
  .opipes .on.return { background: var(--return); }
  .opipes i.on::before { content: ""; position: absolute; inset: 0 0 0 -28px; background: repeating-linear-gradient(90deg, transparent 0 14px, rgba(0,0,0,.38) 14px 28px); animation: opipeh .9s linear infinite; }
  .opipes i.v.on::before { inset: -28px 0 0; background: repeating-linear-gradient(180deg, transparent 0 14px, rgba(0,0,0,.38) 14px 28px); animation-name: opipev; }
  .opipes i.back.on::before { animation-direction: reverse; }
  @keyframes opipeh { to { transform: translateX(28px); } }
  @keyframes opipev { to { transform: translateY(28px); } }
  .opipes span { font-size: 12px; line-height: 16px; font-weight: 600; white-space: nowrap; color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
  .oheater { height: 24px; fill: var(--ov-dry); }
  .oheater.on { fill: var(--supply); }
  .oheater.loop { fill: none; stroke: var(--ov-dry); stroke-width: 3; }
  .oheater.loop.on { stroke: var(--supply); }
  .oline b[class^="w-"]::before { content: ""; display: inline-block; width: 8px; height: 8px; margin-right: 6px; border-radius: 50%; background: var(--dot, transparent); }
  .w-supply { --dot: var(--supply); }
  .w-return { --dot: var(--return); }
  .olegend { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 12px; color: var(--secondary-text-color); }
  .olegend:empty { display: none; }
  .olegend span { display: flex; align-items: center; gap: 6px; }
  .olegend i { width: 22px; height: 5px; border-radius: 2px; background: var(--ov-dry); }
  .olegend .supply { background: var(--supply); }
  .olegend .return { background: var(--return); }
  .olegend .scale { width: 44px; }
  .olegend .supply.scale { background: linear-gradient(90deg, var(--ov-pink), var(--ov-red)); }
  .olegend .return.scale { background: linear-gradient(90deg, var(--ov-sky), var(--ov-blue)); }
  .olegend .on { background: repeating-linear-gradient(90deg, var(--ov-stripes) 0 6px, color-mix(in srgb, var(--ov-stripes) 60%, #000) 6px 12px); }
  @media (prefers-reduced-motion: reduce) { .opipes i.on::before { animation: none; } }

  /* Room window: the chain from target to water, then the same in words */
  .odetail .dbox { width: min(860px, 94vw); max-height: 92vh; }
  .odetail .dhead { align-items: center; }
  .odetail .dhead .dtitle { flex: 0 1 auto; font-size: 22px; }
  .odetail .dhead .dclose { margin-left: auto; }
  .ochain { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 20px; }
  .ostep { position: relative; padding: 10px 12px; border-radius: 12px; background: var(--hc-soft); }
  .ostep:not(:last-child)::after { content: "→"; position: absolute; right: -17px; top: 50%; transform: translateY(-50%); font-size: 16px; color: var(--secondary-text-color); }
  .ostep small { font-size: 11px; letter-spacing: .04em; text-transform: uppercase; color: var(--secondary-text-color); }
  .ostep b { display: block; margin: 2px 0; font-size: 18px; font-variant-numeric: tabular-nums; }
  .ostep p { margin: 0; font-size: 12px; color: var(--secondary-text-color); }
  .ostep.hot { box-shadow: inset 0 0 0 2px var(--hc-fire); }
  .ostep.dim b { opacity: .5; }
  .ocols { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }
  .ocols h4 { margin: 0 0 8px; font-size: 12px; letter-spacing: .04em; text-transform: uppercase; font-weight: 500; color: var(--secondary-text-color); }
  .ocols h4:not(:first-child) { margin-top: 16px; }
  .ostory { padding: 12px 14px; border-radius: 12px; background: var(--hc-soft); line-height: 1.5; font-size: 14px; }
  .odetail .dbtns { justify-content: flex-end; flex-wrap: wrap; }
  .odetail .dbtns .btn { flex: 0 1 auto; padding: 0 16px; }

  @container (max-width: 700px) {
    .osys { grid-template-columns: minmax(0, 1fr); }
    /* The layout switch next to the title, the facts under both */
    .ohead .htext { flex-basis: 120px; }
    .olayout { order: 1; }
    .ofacts { order: 2; }
  }
  @media (max-width: 700px) {
    ha-card.ov { padding: 12px; }
    .odetail .dbox { width: 100vw; height: 100vh; max-height: none; border-radius: 0; }
    .ochain { grid-template-columns: minmax(0, 1fr); }
    .ostep:not(:last-child)::after { content: "↓"; right: auto; left: 50%; top: auto; bottom: -20px; transform: translateX(-50%); }
    .ocols { grid-template-columns: minmax(0, 1fr); }
  }
`;

  // src/overview.js
  var FROM_INTEGRATION = ["boiler", "hot_water", "flame", "flow_limit", "outdoor"];
  var FROM_DIYLESS = {
    modulation: "diyless_modulation",
    pressure: "diyless_pressure",
    fault: "diyless_fault"
  };
  var FLAME = "M24 4 C28 16 40 24 40 40 C40 52 33 58 24 58 C15 58 8 52 8 40 C8 30 14 26 17 18 C19 24 21 24 22 22 C22 14 22 9 24 4 Z";
  var DOCS = "https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/docs/overview-card.md";
  var LAYOUT_KEY = "cloudless-overview-layout";
  var SOURCES = { switch: trMark("On/off"), otgw: trMark("OpenTherm Gateway") };
  var signed = (v) => v === null ? null : `${v.toFixed(1)}°`;
  var CloudlessOverviewCard = class extends HeatingControlCard {
    constructor() {
      super();
      this._tiles = /* @__PURE__ */ new Map();
      this._width = 0;
      this._phone = false;
      this._resize = window.ResizeObserver && new ResizeObserver(() => this._resized());
      this.shadowRoot.addEventListener("click", (ev) => this._tap(ev));
      this.shadowRoot.addEventListener("keydown", (ev) => {
        if (
          /** @type {KeyboardEvent} */
          ev.key === "Escape"
        ) this._dismissDialog();
      });
    }
    static getConfigElement() {
      return document.createElement("cloudless-overview-card-editor");
    }
    getCardSize() {
      return 12;
    }
    getGridOptions() {
      return (
        /** @type {any} */
        { columns: "full", rows: "auto" }
      );
    }
    // As a panel of Home Assistant: no setConfig, but panel (with an optional config) and narrow.
    set panel(panel) {
      this.toggleAttribute("panel", !!panel);
      const config = { ...panel && panel.config };
      delete config._panel_custom;
      this.setConfig(config);
    }
    set narrow(narrow) {
      this._narrow = !!narrow;
      if (this._config) this._update();
    }
    get hass() {
      return this._hass;
    }
    set hass(hass) {
      if (!this._config) this.setConfig({});
      super.hass = hass;
    }
    _build() {
      this.shadowRoot.innerHTML = `
      <style>${OVERVIEW_STYLE}</style>
      <ha-card class="ov">
        <div id="fault" data-e=""><ha-icon icon="mdi:alert-octagon"></ha-icon><div>${esc(tr("Boiler fault"))}<small>${esc(tr("The boiler reports a fault. Check its display; heating may not work."))}</small></div></div>
        <div class="head ohead">
          <button class="omenu" id="menu" data-act="menu" aria-label="${esc(tr("Menu"))}"><ha-icon icon="mdi:menu"></ha-icon></button>
          <button class="icon" data-act="boiler" title="${esc(tr("Boiler"))}"><ha-icon id="flame" icon="mdi:fire-off"></ha-icon><span id="drip"></span></button>
          <div class="htext" data-act="winner">
            <div class="title" id="title"></div>
            <div class="winner" id="winner"></div>
            <div class="sub" id="sub"></div>
            <div class="flowline" id="flowline"><ha-icon id="drop" icon="mdi:water"></ha-icon><span id="flowText"></span></div>
          </div>
          <div class="ofacts" id="facts"></div>
          <button class="olayout" id="layout" data-act="layout"><ha-icon></ha-icon></button>
        </div>
        <div class="note shadown" id="shadown"><ha-icon icon="mdi:eye-outline"></ha-icon><span>${esc(tr("Shadow mode: this shows what it would do, nothing is controlled."))}</span></div>
        <div class="note" id="sched" data-e=""><ha-icon icon="mdi:calendar-clock"></ha-icon><span>${esc(tr("Central heating switch is off"))}</span></div>
        <div class="note" id="warn" data-e=""><ha-icon icon="mdi:alert"></ha-icon><span id="warnText"></span></div>
        <div class="note" id="lost"><ha-icon icon="mdi:alert"></ha-icon><span id="lostText"></span></div>
        <div class="osys" id="sys">
          <div class="oboiler" id="oboiler">
            <h2>${esc(tr("Boiler"))}<span id="source"></span></h2>
            <div class="oburn">
              <div class="oflame" id="burner" role="img">
                ${this._flameHtml()}
              </div>
              <div class="opump" id="pump" role="img" data-e="">${this._pumpHtml()}</div>
            </div>
            <div class="ostate" id="bstate"></div>
            <div id="blines"></div>
          </div>
          <div class="orooms" id="rooms"></div>
        </div>
        <div class="olegend" id="legend"></div>
        <a class="ohelp" id="help" target="_blank" rel="noreferrer"><ha-icon icon="mdi:help-circle-outline"></ha-icon><span></span></a>
      </ha-card>`;
      const $ = (id) => this.shadowRoot.getElementById(id);
      this._el = /** @type {any} */
      { card: this.shadowRoot.querySelector("ha-card") };
      for (const id of [
        "title",
        "winner",
        "sub",
        "flame",
        "flowline",
        "flowText",
        "sched",
        "warn",
        "warnText",
        "lost",
        "lostText"
      ])
        this._el[id] = $(id);
      for (const id of ["menu", "facts", "shadown", "source", "burner", "pump", "bstate", "blines", "rooms", "fault"])
        this._el[id] = $(id);
      for (const id of ["layout", "sys", "oboiler", "legend", "help"]) this._el[id] = $(id);
      this._planKey = null;
      this._pipes = document.createElement("div");
      this._pipes.className = "opipes";
      this._pipes.setAttribute("aria-hidden", "true");
      this._tiles.clear();
      this._dlg = this._detail = null;
    }
    _flameHtml() {
      const pathHtml = (cls) => `<path class="${esc(cls)}" d="${esc(FLAME)}"></path>`;
      const inner = [
        `<ellipse class="glow" cx="24" cy="40" rx="22" ry="20"></ellipse>`,
        pathHtml("out"),
        pathHtml("f f1"),
        `<g transform="translate(5 14) scale(.78)">${[pathHtml("f f2")].join("")}</g>`,
        `<g transform="translate(12 30) scale(.5)">${[pathHtml("f f3")].join("")}</g>`
      ];
      return `<svg viewBox="0 0 48 60" aria-hidden="true">${inner.join("")}</svg>`;
    }
    // A pump as in a piping diagram: the water pipe through a housing with a wheel, which turns while it pumps.
    _pumpHtml() {
      const bladesHtml = [0, 90, 180, 270].map((a) => `<path d="M24 24 C25 17 29 14 33 14" transform="rotate(${fmt(a, 0)} 24 24)"></path>`).join("");
      return `<svg viewBox="0 0 48 48" aria-hidden="true"><path class="pipe" d="M0 24 H7 M41 24 H48"></path><circle class="case" cx="24" cy="24" r="17"></circle><g class="wheel">${[bladesHtml].join("")}</g><circle class="hub" cx="24" cy="24" r="3"></circle></svg>`;
    }
    // What a tap does. Only inside this card and its room window: the schedule editor handles its own taps.
    _tap(ev) {
      const at = (sel) => ev.target.closest(sel);
      if (!at(".ov, .odetail")) return;
      const act = at("[data-act]");
      const entity = at("[data-e]");
      const tile = at("[data-room]");
      const room = tile ? tile.dataset.room : this._detail;
      if (act) this._act(act.dataset.act, room);
      else if (tile) this._openRoom(room);
      else if (entity) this._moreInfo(entity.dataset.e);
    }
    _act(name, room) {
      const acts = {
        menu: () => this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true })),
        boiler: () => this._moreInfo(this._iconTarget),
        winner: () => this._flowHead ? this._moreInfo(this._config.water_flow) : this._openRoom(this._winnerEntity),
        target: () => this._setTarget(room),
        close: () => this._closeDialog(),
        pid: () => this._openPid(),
        schedule: () => this._editor(room),
        history: () => this._goto(`/history?entity_id=${encodeURIComponent(this._historyIds(room).join(","))}`),
        layout: () => this._switchLayout(),
        areas: () => this._goto("/config/areas/dashboard"),
        edit: () => this._goto(`/config/integrations/integration/${INTEGRATION}`)
      };
      acts[name]();
    }
    // The room's target and how long it lasts, as in the Rooms tab. A room that can't take one yet (no
    // schedule, unavailable) opens its window, which says why.
    _setTarget(room) {
      const a = this._attrs(room);
      const locked = isBad(this._state(room)) || ["none", "blocked"].includes(a.schedule_state);
      if (locked) this._openRoom(room);
      else this._targetTap(room);
    }
    _isAdmin() {
      return !!(this._hass.user && this._hass.user.is_admin);
    }
    // The settings of whichever PID runs the boiler. Flow PID: the integration's own settings. Boiler PID: its
    // Kp, Ki and Kd in a window; when the integration doesn't know those numbers, the thermostat's device page.
    _openPid() {
      if (this._pidMode === "flow") return this._goto(`/config/integrations/integration/${INTEGRATION}`);
      const known = this._systemAttrs().boiler_entities || {};
      const gains = pidGains(known, (id2) => this._state(id2));
      if (gains.length) return this._pidDialog(gains);
      const id = this._source.entity;
      const entry = (this._hass.entities || {})[id];
      if (this._isAdmin() && entry && entry.device_id) return this._goto(`/config/devices/device/${entry.device_id}`);
      return this._moreInfo(id);
    }
    _pidDialog(gains) {
      const html = `${this._head(tr("Boiler PID"), "")}${pidHtml(gains, this._isAdmin())}`;
      this._openDialog(html, (d) => {
        d.querySelector(".cancel").addEventListener("click", () => this._closeDialog());
        const save = d.querySelector(".save");
        if (!save) return;
        const inputs = [...d.querySelectorAll("input")];
        const typed = (id) => inputs.find((i) => i.dataset.id === id).value;
        const check = () => save.disabled = pidChanges(gains, typed) === null;
        inputs.forEach((i) => i.addEventListener("input", check));
        save.addEventListener("click", () => {
          (pidChanges(gains, typed) || []).forEach(
            ({ id, value }) => this._call(id.split(".")[0], "set_value", { entity_id: id, value })
          );
          this._closeDialog();
        });
      });
    }
    _historyIds(entityId) {
      const d = this._attrs(entityId).devices || {};
      return [entityId, d.sensor, ...d.trvs || [], d.pump].filter((id) => id && this._state(id));
    }
    // New HTML only when it differs, so nothing flickers and taps are not lost; the focus stays where it was.
    _put(el, html) {
      if (el._html === html) return;
      el._html = html;
      const act = this.shadowRoot.activeElement;
      const sel = act && el.contains(act) && act.id ? `#${act.id}` : null;
      el.innerHTML = html;
      if (sel && el.querySelector(sel)) el.querySelector(sel).focus();
    }
    // Attributes of the integration's winning room sensor (boiler_entities, heat_source).
    _systemAttrs() {
      const id = this._ownEntity("winner");
      return id ? this._attrs(id) : {};
    }
    // An entity of the integration by its translation key, or null.
    _ownEntity(key) {
      const ents = this._hass.entities || {};
      const id = Object.keys(ents).find((k) => ents[k].platform === INTEGRATION && ents[k].translation_key === key);
      return id && this._state(id) ? id : null;
    }
    // Boiler entities the configuration leaves out: from the integration, else the defaults.
    _fillConfig(system) {
      const known = system.boiler_entities || {};
      const open = (k) => this._own[k] === void 0;
      FROM_INTEGRATION.filter(open).forEach((k) => this._config[k] = known[k] || DEFAULTS[k] || null);
      Object.keys(FROM_DIYLESS).filter(open).forEach((k) => this._config[k] = this._ownEntity(FROM_DIYLESS[k]) || DEFAULTS[k]);
    }
    // Without a flame or central heating sensor the heat source's own state says whether it is on.
    _burner() {
      const c = this._config;
      this._plain = !this._state(c.boiler) && !this._state(c.flame);
      if (!this._plain) return super._burner();
      const src = this._state(this._source.entity);
      const action = src && src.attributes.hvac_action;
      const on = this._source.type === "switch" ? isOnState(src) : action ? action === "heating" : this._anyWinner(this._rooms());
      const offline = !!src && src.state === "unavailable";
      const chActive = on && !offline;
      return { offline, chActive, dhw: this._on(c.hot_water), firing: chActive, flameState: void 0 };
    }
    _anyWinner(rooms) {
      return rooms.some((r) => this._attrs(r.entity).is_winner === true);
    }
    _update() {
      if (!this._el || !this._hass) return;
      const e = this._el;
      const system = this._systemAttrs();
      this._source = system.heat_source || {};
      this._fillConfig(system);
      const rooms = this._rooms();
      const house = this._houseRooms(rooms);
      const b = this._boilerStatus();
      const w = this._winnerInfo(house);
      this._winnerEntity = w.entity;
      const h = this._houseStatus(house, b.chDisabled);
      this._headline(b, h, w);
      const flowing = this._flowStatus(b, w);
      const icon = this._headerIcon(b, flowing);
      const cold = icon === "mdi:water-pump";
      e.flame.setAttribute("icon", icon);
      this._iconTarget = this._iconTargetFor(b, cold);
      this._updateWarnings(b, h.chOff);
      this._updateCardClasses(b, cold);
      this._updateHead(house);
      this._put(e.facts, this._factsHtml(house, b));
      this._updateBoiler(b);
      this._updateTiles(rooms, b);
    }
    // Title, menu button, shadow note and what the banners open.
    _updateHead(house) {
      const e = this._el;
      const c = this._config;
      e.title.textContent = this._own.title === void 0 ? tr(c.title || "") : c.title || "";
      [
        [e.fault, c.fault],
        [e.sched, c.ch_enabled],
        [e.warn, c.pressure]
      ].forEach(([el, id]) => el.dataset.e = id || "");
      e.shadown.classList.toggle(
        "show",
        house.some((r) => this._attrs(r.entity).shadow === true)
      );
      const menu = this.hasAttribute("panel") && (this._narrow || this._hass.dockedSidebar === "always_hidden");
      e.menu.classList.toggle("show", menu);
    }
    // A measured value from an entity's state, or null.
    _value(id) {
      const s = this._state(id);
      return s ? num(s.state) : null;
    }
    // Outdoor temperature: a sensor, or a weather entity's temperature.
    _outdoor() {
      const s = this._state(this._config.outdoor);
      return s ? num(s.state) ?? num(s.attributes.temperature) : null;
    }
    _factsHtml(house, b) {
      const c = this._config;
      this._pidMode = this._pidModeOf(house);
      const pid = this._pidMode === "boiler" || this._pidMode === "flow" && this._isAdmin();
      const fact = (key, label, value, entity, bad) => value === null ? "" : `<button class="ofact${bad ? " bad" : ""}" id="fact-${esc(key)}"${entity ? ` data-e="${esc(entity)}"` : ""}><b>${esc(value)}</b><span>${esc(label)}</span></button>`;
      const out = this._outdoor();
      const flow = this._value(c.water_flow);
      const asking = house.filter((r) => asksForHeat(this._attrs(r.entity))).length;
      return [
        fact("outdoor", tr("Outdoor"), out === null ? null : `${fmt(out)}°`, c.outdoor),
        fact("pressure", tr("Pressure"), isNaN(b.p) ? null : `${fmt(b.p)} bar`, c.pressure, b.lowP || b.highP),
        fact("tap", tr("Tap water"), flow > 0 ? `${fmt(flow)} L/min` : null, c.water_flow),
        fact("asking", tr("Rooms asking"), tr("{n} of {total}", { n: asking, total: house.length }), null),
        pid ? `<button class="ofact" id="fact-mode" data-act="pid" title="${esc(tr("PID settings"))}"><b>${esc(this._controlMode())}<ha-icon icon="mdi:cog"></ha-icon></b><span>${esc(tr("Control"))}</span></button>` : fact("mode", tr("Control"), this._controlMode(), null)
      ].join("");
    }
    // Which PID works out how hard the boiler burns: the integration's, the boiler thermostat's, or none.
    _pidModeOf(house) {
      if (house.some((r) => this._attrs(r.entity).flow)) return "flow";
      return ["climate", "otgw"].includes(this._source.type) ? "boiler" : null;
    }
    _controlMode() {
      if (this._pidMode) return this._pidMode === "flow" ? tr("Flow PID") : tr("Boiler PID");
      return this._source.type === "switch" ? tr("On/off") : null;
    }
    // The water at the boiler, null for a sensor that is not there.
    _water() {
      return { flow: this._value(this._config.flow_temp), ret: this._value(this._config.return_temp) };
    }
    _boilerState(b) {
      const states = [
        [b.offline, tr("Offline")],
        [b.fault, tr("Fault")],
        [this._plain, b.firing ? tr("On") : tr("Off")],
        [b.dhw, tr("Hot water")],
        [b.heating, tr("Heating")],
        [b.pumping, tr("Pumping")]
      ];
      const hit = states.find(([when]) => when);
      return hit ? hit[1] : tr("Idle");
    }
    _updateBoiler(b) {
      const e = this._el;
      const on = b.firing && !b.fault;
      e.burner.style.setProperty("--m", String(b.mod === null ? 0.5 : Math.max(0, Math.min(1, b.mod / 100))));
      e.burner.classList.toggle("on", on);
      e.burner.classList.toggle("dhw", b.dhw);
      e.burner.setAttribute("aria-label", on ? tr("Burner on") : tr("Burner off"));
      this._updatePump(b);
      e.source.textContent = SOURCES[this._source.type] ? tr(SOURCES[this._source.type]) : "";
      e.bstate.textContent = this._boilerState(b);
      this._put(e.blines, this._linesHtml(b));
    }
    // Pumping to the rooms, with or without the burner: the boiler's own central heating signal. While tap
    // water is heated the boiler keeps its water to itself. No icon without that signal: never a guess.
    _updatePump(b) {
      const el = this._el.pump;
      const id = this._config.boiler;
      const signal = this._state(id);
      const known = !!signal && !isBad(signal);
      const on = known && b.chActive && !b.dhw && !b.fault;
      const text = on ? tr("Pumping to the rooms") : tr("Not pumping to the rooms");
      el.style.display = known ? "" : "none";
      el.dataset.e = known ? id : "";
      el.classList.toggle("on", on);
      el.setAttribute("aria-label", text);
      el.title = text;
    }
    _linesHtml(b) {
      const c = this._config;
      const { flow, ret } = this._water();
      const asked = this._flowAsked();
      const spread = flow === null || ret === null ? null : flow - ret;
      const out = [
        b.fault ? "" : this._modulationHtml(b.mod),
        this._lineHtml(tr("Flow"), signed(flow), c.flow_temp, "w-supply"),
        this._lineHtml(tr("Return"), signed(ret), c.return_temp, "w-return"),
        asked ? this._lineHtml(asked.label, degrees(asked.value), asked.entity) : "",
        this._lineHtml(tr("Flow − return"), signed(spread)),
        // Only while it burns: a boiler that is off condenses nothing
        b.firing && !b.fault ? this._condensingHtml(ret) : "",
        this._plain && flow === null ? `<div class="oline">${esc(tr("No flame or temperature sensors"))}</div>` : "",
        this._hotWaterHtml(b.dhw)
      ];
      return out.join("");
    }
    // One line of the boiler block; nothing for a missing value.
    _lineHtml(label, value, entity = null, cls = "") {
      if (value === null) return "";
      return `<div class="oline"${entity ? ` data-e="${esc(entity)}"` : ""}><span>${esc(label)}</span><b class="${esc(cls)}">${esc(value)}</b></div>`;
    }
    _modulationHtml(mod) {
      if (mod === null) return "";
      const width = Math.max(0, Math.min(100, mod));
      return `<div class="omod"><div style="width:${fmt(width, 0)}%"></div></div>${this._lineHtml(tr("Modulation"), `${fmt(mod, 0)} %`, this._config.modulation)}`;
    }
    _condensingHtml(ret) {
      if (ret === null) return "";
      const yes = ret < CONDENSING_RETURN;
      return this._lineHtml(tr("Condensing"), yes ? tr("yes") : tr("no"), this._config.return_temp, yes ? "ok" : "warn");
    }
    _hotWaterHtml(on) {
      const id = this._config.hot_water;
      if (!this._state(id)) return "";
      return `<div class="ohot" data-e="${esc(id)}"><ha-icon icon="mdi:shower-head"></ha-icon>${esc(on ? tr("Hot water running") : tr("Hot water off"))}</div>`;
    }
    // The flow asked for with Flow from the integration; else the boiler's limit, or what the thermostat asks.
    _flowAsked() {
      const c = this._config;
      const asked = { label: tr("Flow asked"), value: this._value(c.flow_setpoint), entity: c.flow_setpoint };
      const limit = { label: tr("Flow limit"), value: this._value(c.flow_limit), entity: c.flow_limit };
      const own = this._rooms().some((r) => this._attrs(r.entity).flow);
      return (own ? [asked, limit] : [limit, asked]).find((x) => x.value > 0) || null;
    }
    // ------------------------------------------------------------------ rooms
    _updateTiles(rooms, b) {
      const box = this._el.rooms;
      const key = rooms.map((r) => r.entity).join();
      if (key !== this._rowKey || !this._tiles.size) {
        this._rowKey = key;
        this._tiles.clear();
        this._rows = new Map(rooms.map((r) => [r.entity, { room: r, pending: null, timer: null, clear: null }]));
        box.innerHTML = rooms.length ? "" : `<div class="empty">${esc(tr("No rooms found"))}</div>`;
        rooms.forEach((r) => {
          const el = document.createElement("div");
          el.dataset.room = r.entity;
          this._tiles.set(r.entity, el);
        });
        this._planKey = null;
        this._watchSizes();
      }
      this._arrange(rooms);
      if (this._indexed !== this._hass.entities) {
        this._indexed = this._hass.entities;
        this._index = deviceIndex(this._indexed);
      }
      const hub = { state: (id) => this._state(id), entities: this._hass.entities, index: this._index };
      this._views = new Map(rooms.map((r) => [r.entity, this._roomView(r, b, hub)]));
      this._views.forEach((v, id) => {
        const el = this._tiles.get(id);
        el.className = `otile k-${v.kind}${v.flows ? " flows" : ""}${v.a.sensor_lost ? " lost" : ""}`;
        this._put(el, this._tileHtml(v));
      });
      this._status = b;
      const lost = lostWarning([...this._views.values()].map((x) => ({ label: x.label, lost: x.a.sensor_lost })));
      this._el.lost.classList.toggle("show", !!lost);
      this._el.lostText.textContent = lost;
      this._drawPipes();
      this._renderDetail();
    }
    // --------------------------------------------------------------- layout
    _watchSizes() {
      if (!this._resize) return;
      this._resize.disconnect();
      [this._el.sys, this._el.oboiler, ...this._tiles.values()].forEach((el) => this._resize.observe(el));
    }
    _resized() {
      const width = this._el.sys.clientWidth;
      if (!width) return;
      const wider = width !== this._width;
      this._width = width;
      if (!this._views) return;
      if (wider) this._arrange(this._rooms());
      this._places = null;
      this._drawPipes();
    }
    // Puts the boiler and the tiles in the chosen layout. The elements themselves stay the same, so nothing
    // is drawn again; without a change in the layout, the rooms or the floors this does nothing.
    _arrange(rooms) {
      const h = this._hass;
      const placed = placeRooms(
        rooms.map((r) => ({
          entity: r.entity,
          floor: floorOf(h, roomEntities(r.entity, this._attrs(r.entity).devices))
        })),
        floorOf(h, this._boilerPlace()),
        h.floors || {}
      );
      const width = this._width || this._el.sys.clientWidth;
      if (width) this._phone = phoneWide(width, this._phone);
      this._layout = pickLayout(this._chosen(), this._config.layout, !!placed.floors[0].id, this._phone);
      const house = this._layout === "house" && rooms.length > 0;
      const plan = house ? housePlan(placed, width || 1200) : null;
      const key = JSON.stringify([plan, this._isAdmin()]);
      if (key === this._planKey) return;
      this._planKey = key;
      this._plan = plan;
      this._places = null;
      this._updateSwitch(rooms.length > 0);
      this._updateHelp(house);
      this._el.sys.classList.toggle("house", house);
      if (plan) this._buildHouse(plan);
      else {
        this._el.rooms.append(...this._tiles.values());
        this._el.sys.replaceChildren(this._el.oboiler, this._el.rooms, this._pipes);
      }
    }
    // Where the boiler hangs: the area of the integration's own device first, because the user can set that
    // without touching anything else; then the boiler's sensors and the thermostat it is run by.
    _boilerPlace() {
      const c = this._config;
      return [this._ownEntity("winner"), c.boiler, c.flame, c.flow_temp, this._source.entity];
    }
    _buildHouse(plan) {
      const rowHtml = (row, i) => {
        const cls = `${row.loft ? " loft" : ""}${row.below ? " below" : ""}`;
        const nameHtml = row.name ? `<span class="ofname" title="${esc(row.name)}">${esc(row.name)}</span>` : "";
        return `<div class="ofloor${esc(cls)}" data-row="${fmt(i, 0)}">${[nameHtml].join("")}<div class="orow${row.wide ? " wide" : ""}" style="--n:${fmt(row.cells.length, 0)}"></div></div>`;
      };
      const slabHtml = (row, i) => `<div class="oslab${row.last ? "" : " inner"}" data-slab="${fmt(i, 0)}"></div>`;
      const under = plan.rows.findIndex((r) => r.below);
      const ground = `<div class="oground"></div>`;
      const floors = plan.rows.flatMap((r, i) => [i && i === under ? ground : "", rowHtml(r, i), slabHtml(r, i)]).slice(1);
      if (under < 1) floors.push(ground);
      const box = document.createElement("div");
      box.className = `ohouse${plan.narrow ? " narrow" : ""}`;
      const roofHtml = `<div class="oroof"><i class="ochimney"><i></i><i></i><i></i></i><i class="oedge"></i><i class="oinside"></i><i class="otop"></i></div>`;
      box.innerHTML = `<div class="oupper${plan.rows[0].loft ? " sloped" : ""}">${[roofHtml, floors[0]].join("")}</div>${floors.slice(1).join("")}`;
      box.querySelectorAll(".orow").forEach((el, i) => el.append(...plan.rows[i].cells.map((id) => this._cell(id))));
      this._el.sys.replaceChildren(box, ...this._looseBox(plan), this._pipes);
    }
    _cell(id) {
      return id === BOILER ? this._el.oboiler : this._tiles.get(id);
    }
    // Under the house: the rooms Home Assistant has no floor for, or how to get floors at all.
    _looseBox(plan) {
      if (plan.floors && !plan.loose.length) return [];
      const box = document.createElement("div");
      box.className = "oloose";
      const text = plan.floors ? tr("Home Assistant doesn't know the floor of these rooms yet.") : tr("Home Assistant doesn't know your floors yet, so every room is on one floor.");
      const linkHtml = this._isAdmin() ? `<button class="olink" id="act-areas" data-act="areas">${esc(tr("Set areas and floors"))}</button>` : "";
      box.innerHTML = `<p><ha-icon icon="mdi:floor-plan"></ha-icon><span>${esc(text)} ${[linkHtml].join("")}</span></p><div class="orooms${plan.looseWide ? " wide" : ""}"></div>`;
      box.querySelector(".orooms").append(...plan.loose.map((id) => this._cell(id)));
      return [box];
    }
    // The button in the header shows the layout it switches to.
    _updateSwitch(show) {
      const el = this._el.layout;
      const text = this._layout === "house" ? tr("Show as tiles") : tr("Show as a house");
      el.style.display = show ? "" : "none";
      el.title = text;
      el.setAttribute("aria-label", text);
      el.firstElementChild.setAttribute("icon", this._layout === "house" ? "mdi:view-grid-outline" : "mdi:home-outline");
    }
    // The link to the documentation under the card. Always there in the house: a room can also be on the wrong floor.
    _updateHelp(house) {
      const el = this._el.help;
      el.href = house ? `${DOCS}#the-house` : DOCS;
      el.lastElementChild.textContent = house ? tr("Room on the wrong floor? How to set it up") : tr("About this overview");
    }
    _switchLayout() {
      const setting = LAYOUTS.includes(this._config.layout) ? this._config.layout : null;
      this._choice = { layout: this._layout === "house" ? "tiles" : "house", setting };
      try {
        window.localStorage.setItem(LAYOUT_KEY, JSON.stringify(this._choice));
      } catch {
      }
      this._arrange(this._rooms());
      this._drawPipes();
    }
    // ---------------------------------------------------------------- pipes
    // Measured only after something moved or changed size, never on every state: that would make a slow
    // tablet work out the page each time.
    _drawPipes() {
      const any = this._tiles.size > 0;
      const water = this._water();
      this._el.card.style.setProperty("--supply-deep", `${waterShade("supply", water.flow)}%`);
      this._el.card.style.setProperty("--return-deep", `${waterShade("return", water.ret)}%`);
      this._put(this._el.legend, any ? this._legendHtml() : "");
      if (!any) return this._put(this._pipes, "");
      const counts = new Map([...this._views].map(([id, v]) => [id, heatersOf(v).length]));
      const key = [...counts.values()].join();
      if (!this._places || !this._resize || key !== this._heaters) this._places = this._measure(counts);
      this._heaters = key;
      const label = (text, v) => v === null ? "" : `${text} ${Math.round(v)}°`;
      const labels = { supply: label(tr("Flow"), water.flow), back: label(tr("Return"), water.ret) };
      this._put(this._pipes, pipesHtml(this._places, this._views, labels));
    }
    // counts: how many radiators each room has
    _measure(counts) {
      const { sys, rooms, oboiler, bstate } = this._el;
      if (this._plan) return housePlaces(sys, this._plan, BOILER, this._tiles, counts, bstate);
      const single = oneColumn(rooms);
      sys.classList.toggle("single", single);
      return tilePlaces(sys, rooms, this._tiles, counts, oboiler, single);
    }
    // What the colours mean; without a temperature sensor their strength says nothing.
    _legendHtml() {
      const { flow, ret } = this._water();
      const item = (cls, text) => `<span><i class="${esc(cls)}"></i>${esc(text)}</span>`;
      return [
        flow === null ? item("supply", tr("Flow")) : item("supply scale", tr("Flow: hotter is deeper red")),
        ret === null ? item("return", tr("Return")) : item("return scale", tr("Return: cooler is deeper blue")),
        item("on", tr("Stripes: water flows")),
        item("dry", tr("No flow"))
      ].join("");
    }
    // What was chosen on this device, or null.
    _chosen() {
      if (this._choice === void 0) {
        this._choice = null;
        try {
          this._choice = JSON.parse(window.localStorage.getItem(LAYOUT_KEY) || "null");
        } catch {
        }
      }
      return this._choice;
    }
    // Everything a tile and the room window show of a room.
    _roomView(room, b, hub) {
      const runs = !b.fault;
      const ctx = {
        heating: runs && b.heating,
        pumping: runs && b.pumping,
        offline: b.offline,
        winner: this._winnerEntity
      };
      const st = this._rowState({ pending: null, timer: null, clear: null, room }, room, ctx);
      const survives = st.a.sensor_lost === "trv" && !st.isOff && !st.paused;
      const a = survives ? { ...st.a, temperature: st.a.effective_target } : st.a;
      const devs = roomDevices(st.a.devices, st.a.valves, room.label, hub);
      const line = decisionLine(st.a) || this._schedLine(st.a, !st.isOff, st.follows);
      const badge = badgeOf(st, ctx);
      return {
        entity: room.entity,
        label: room.label,
        a,
        isOff: st.isOff,
        kind: badge.kind,
        badge: badge.text,
        line: line ? line.text : "",
        gap: gapOf(a),
        asks: asksForHeat(a),
        flows: waterFlows(devs, b),
        onOff: this._source.type === "switch",
        devs
      };
    }
    _tileHtml(v) {
      const id = v.entity.replace(/\W/g, "-");
      const short = v.isOff || v.gap === null ? 0 : Math.max(0, Math.min(1, v.gap / 2)) * 100;
      const sign = v.a.sensor_lost ? `<ha-icon class="osign" icon="mdi:alert"></ha-icon>` : "";
      return `<div class="oth">${[sign].join("")}<button class="oname" id="name-${esc(id)}">${esc(v.label)}</button><span class="obadge k-${esc(v.kind)}">${esc(v.badge)}</span></div>
      <button class="otemps" id="temp-${esc(id)}" data-act="target" title="${esc(tr("Set the temperature and for how long"))}"><b>${fmt(v.a.current_temperature)}°</b><span>→ ${esc(v.isOff || v.a.sensor_lost === "off" ? tr("Off") : degrees(v.a.temperature))}</span></button>
      <div class="ogap"><div style="width:${fmt(short, 0)}%"></div></div>
      <div class="owhy">${esc(v.line)}</div>
      <div class="odevs">${this._devicesHtml(v, true)}</div>${this._requestHtml(v.a.flow)}`;
    }
    // With Flow from the integration: the water temperature this room asks for.
    _requestHtml(f) {
      if (!f) return "";
      const n = num(f.request) > 0 ? `${Math.round(num(f.request))}°` : "—";
      const text = f.sets_the_flow ? tr("{n} · sets the flow", { n }) : n;
      return `<div class="oreq"><span>${esc(tr("Flow request"))}</span><b class="${f.sets_the_flow ? "sets" : ""}">${esc(text)}</b></div>`;
    }
    _devicesHtml(v, tile = false) {
      const { sensor, trvs, windows, pump } = v.devs;
      const row = (icon, d, value, warn) => `<div class="odev"${d === pump ? "" : ` data-e="${esc(d.id)}"`}><ha-icon icon="${esc(icon)}"></ha-icon><span class="n">${esc(d.name)}${this._batteryHtml(d)}</span><span class="v${d.gone || warn ? " warn" : ""}">${d.gone ? esc(tr("unavailable")) : esc(value)}</span></div>`;
      const out = tile && repeatsReading(sensor, v.a.current_temperature) ? [] : [this._sensorHtml(sensor, trvs, row)];
      trvs.forEach((t) => out.push(this._trvHtml(t)));
      windows.forEach(
        (x) => out.push(
          row(x.on ? "mdi:window-open-variant" : "mdi:window-closed-variant", x, x.on ? tr("open") : tr("closed"), x.on)
        )
      );
      if (pump) out.push(row("mdi:pump", pump, pump.on ? tr("running") : tr("off")));
      return out.join("");
    }
    _sensorHtml(sensor, trvs, row) {
      if (sensor) return row("mdi:thermometer", sensor, sensor.temp === null ? "–" : signed(sensor.temp));
      const text = trvs.length ? tr("No room sensor: uses the TRV reading") : tr("No room sensor");
      return `<div class="odev miss"><ha-icon icon="mdi:thermometer-off"></ha-icon><span class="n">${esc(text)}</span></div>`;
    }
    _batteryHtml(d) {
      if (d.battery === null) return "";
      return `<span class="low">${esc(d.battery > 0 ? tr("battery {n}%", { n: Math.round(d.battery) }) : tr("battery low"))}</span>`;
    }
    // A radiator valve: how far it is open, or only open or closed. Not its own temperature, nothing uses it.
    _trvHtml(t) {
      const bar = `<span class="ovalve"><div style="width:${fmt(Math.max(0, Math.min(100, t.pct ?? 0)), 0)}%"></div></span><span>${esc(t.pct ?? 0)}%</span>`;
      const word = t.open === null ? "" : `<span>${esc(t.open ? tr("open") : tr("closed"))}</span>`;
      const parts = t.gone ? [`<span>${esc(tr("unavailable"))}</span>`] : [t.pct === null ? word : bar];
      return `<div class="odev"><ha-icon icon="mdi:radiator"></ha-icon><span class="n">${esc(t.name)}${this._batteryHtml(t)}</span><span class="v${t.gone ? " warn" : ""}">${parts.join("")}</span></div>`;
    }
    // ------------------------------------------------------------ room window
    _openRoom(entityId) {
      if (!this._views || !this._views.has(entityId)) return;
      this._openDialog("", (d) => d.classList.add("odetail"));
      this._detail = entityId;
      this._renderDetail();
      this._dlg.querySelector(".dclose").focus();
    }
    // Follows the live state while it is open.
    _renderDetail() {
      const v = this._detail && this._views.get(this._detail);
      if (!v || !this._dlg || !this._dlg.classList.contains("odetail")) return;
      this._put(this._dlg.querySelector(".dbox"), this._detailHtml(v, this._status));
    }
    _detailHtml(v, b) {
      const P = presetMap(v.a);
      const water = this._water();
      const steps = roomSteps(v, b, water, P).map(
        (s, i) => `<div class="ostep${s.hot ? " hot" : ""}${s.dim ? " dim" : ""}"><small>${esc(i + 1)} · ${esc(s.label)}</small><b>${esc(s.value)}</b><p>${esc(s.why)}</p></div>`
      );
      const btnHtml = (act, text, cls = "") => `<button class="btn${esc(cls)}" id="act-${esc(act)}" data-act="${esc(act)}">${esc(text)}</button>`;
      const buttons = [
        editable(this._state(v.entity)) ? btnHtml("schedule", tr("Schedule")) : "",
        btnHtml("history", tr("History")),
        this._isAdmin() ? btnHtml("edit", tr("Edit room"), " primary") : ""
      ];
      return `<div class="dhead"><div class="dtitle">${esc(v.label)}</div><span class="obadge k-${esc(v.kind)}">${esc(v.badge)}</span>
        <button class="dclose" id="act-close" data-act="close" aria-label="${esc(tr("Close"))}"><ha-icon icon="mdi:close"></ha-icon></button></div>
      <div class="ochain">${steps.join("")}</div>
      <div class="ocols">
        <div><h4>${esc(tr("What happens"))}</h4><div class="ostory">${esc(roomStory(v, b, water, P))}</div>${this._readinessHtml(v)}</div>
        <div><h4>${esc(tr("Devices"))}</h4><div class="odevs">${this._devicesHtml(v)}</div>
          <h4>${esc(tr("Settings"))}</h4><div class="odevs osets">${this._settingsHtml(v)}</div></div>
      </div>
      <div class="dbtns">${buttons.join("")}</div>`;
    }
    _settingsHtml(v) {
      const states = {
        active: tr("on"),
        suspended: tr("suspended"),
        off: tr("off"),
        none: tr("no schedule"),
        blocked: tr("can't be read")
      };
      const row = (icon, label, value, act) => {
        const tag = act ? "button" : "div";
        const attrs = act ? ` id="set-${esc(act)}" data-act="${esc(act)}"` : "";
        const more = act ? `<ha-icon icon="mdi:chevron-right"></ha-icon>` : "";
        return `<${esc(tag)} class="odev${act ? " oset" : ""}"${[attrs].join("")}><ha-icon icon="${esc(icon)}"></ha-icon><span class="n">${esc(label)}</span><span class="v">${esc(value)}${[more].join("")}</span></${esc(tag)}>`;
      };
      const drives = v.a.drives_heat_source === false ? tr("no") : tr("yes");
      const sched = states[v.a.schedule_state];
      return [
        row("mdi:fire", tr("Drives the heat source"), drives, this._isAdmin() ? "edit" : ""),
        sched ? row("mdi:calendar-clock", tr("Schedule"), sched, editable(this._state(v.entity)) ? "schedule" : "") : ""
      ].join("");
    }
    // Heat pump readiness of this room, with the learning feature on (#288).
    _readinessHtml(v) {
      const id = this._ownEntity("learn_heat_pump_readiness");
      if (!id) return "";
      const ent = (this._hass.entities || {})[v.entity];
      const device = ent && (this._hass.devices || {})[ent.device_id];
      const lines = readinessLines(readinessOf(this._attrs(id), device, v.label));
      return `<h4>${esc(tr("Heat pump readiness"))}</h4><div class="ostory" data-e="${esc(id)}">${esc(lines.join(" "))}</div>`;
    }
  };
  var EDITOR_FIELDS = [
    "title",
    "thermostats",
    "boiler",
    "hot_water",
    "flame",
    "modulation",
    "ch_enabled",
    "pressure",
    "fault",
    "water_flow",
    "colors"
  ];
  var LAYOUT_LABEL = trMark("Layout");
  var LAYOUT_NAMES = { auto: trMark("Automatic"), house: trMark("House"), tiles: trMark("Tiles") };
  var EXTRA_FIELDS = [
    { name: "flow_temp", label: trMark("Flow water temperature"), domain: ["sensor"] },
    { name: "return_temp", label: trMark("Return water temperature"), domain: ["sensor"] },
    { name: "flow_setpoint", label: trMark("Flow asked"), domain: ["number", "sensor", "input_number"] },
    { name: "flow_limit", label: trMark("Flow limit"), domain: ["number", "sensor", "input_number"] },
    { name: "outdoor", label: trMark("Outdoor temperature"), domain: ["sensor", "weather"] }
  ].map(({ name, label, domain }) => ({ name, label, selector: { entity: { domain } } }));
  var CloudlessOverviewCardEditor = class extends HeatingControlCardEditor {
    _schema() {
      const shared = SCHEMA.filter((x) => EDITOR_FIELDS.includes(x.name) || !x.name);
      const options = Object.entries(LAYOUT_NAMES).map(([value, label]) => ({ value, label: tr(label) }));
      const layout = (
        /** @type {any} */
        {
          name: "layout",
          label: LAYOUT_LABEL,
          selector: { select: { mode: "dropdown", options } }
        }
      );
      const at = shared.findIndex((x) => x.name === "colors");
      return [shared[0], layout, ...shared.slice(1, at), ...EXTRA_FIELDS, ...shared.slice(at)].map(
        (x) => "title" in x && x.title ? { ...x, title: tr(x.title) } : x
      );
    }
  };

  // src/index.js
  if (!customElements.get("heating-control-card")) {
    customElements.define("heating-control-card", HeatingControlCard);
  }
  if (!customElements.get("heating-control-card-editor")) {
    customElements.define("heating-control-card-editor", HeatingControlCardEditor);
  }
  if (!customElements.get("cloudless-overview-card")) {
    customElements.define("cloudless-overview-card", CloudlessOverviewCard);
  }
  if (!customElements.get("cloudless-overview-card-editor")) {
    customElements.define("cloudless-overview-card-editor", CloudlessOverviewCardEditor);
  }
  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === "heating-control-card"))
    window.customCards.push({
      type: "heating-control-card",
      name: "Cloudless Thermostat Card",
      description: "Heating control for every room of Cloudless Multiroom Thermostat (formerly Heating Control Card): the room the boiler heats for, boiler status and pressure warning.",
      preview: true
    });
  if (!window.customCards.some((c) => c.type === "cloudless-overview-card"))
    window.customCards.push({
      type: "cloudless-overview-card",
      name: "Cloudless Overview Card",
      description: "The whole system of Cloudless Multiroom Thermostat on one screen: the boiler, every room with its sensors and valves, and why each room is heating. For a dashboard view of type Panel.",
      preview: false
    });
  console.info(`%c HEATING-CONTROL-CARD %c ${VERSION} `, "background:#ff5722;color:#fff", "");
})();
