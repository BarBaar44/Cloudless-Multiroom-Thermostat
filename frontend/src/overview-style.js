import { STYLE } from "./style.js";

// Style of the overview card (#411): the style both cards share, then its own.
export const OVERVIEW_STYLE = `${STYLE}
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
