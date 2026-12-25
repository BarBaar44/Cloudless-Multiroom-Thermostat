import { STYLE } from "./style.js";

// Style of the overview card (#411): the style both cards share, then its own.
export const OVERVIEW_STYLE = `${STYLE}
  :host { display: block; --ov-along: color-mix(in srgb, var(--hc-heat) 65%, transparent); --ov-line: var(--divider-color, rgba(127,127,127,.3)); --ov-pump: var(--info-color, #039be5); --ov-ok: var(--success-color, #43a047); --ov-warn: var(--warning-color, #ffa726); }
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

  .osys { display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: 20px; align-items: start; }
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
  .oth { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
  .oname { display: block; min-width: 0; background: none; color: inherit; font-size: 16px; font-weight: 600; text-align: left; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .obadge { flex: none; max-width: 60%; font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 10px; background: var(--ov-line); color: var(--primary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .obadge.k-winner { background: var(--hc-fire); color: #111; }
  .obadge.k-along { background: color-mix(in srgb, var(--hc-heat) 25%, transparent); }
  .obadge.k-reached { background: color-mix(in srgb, var(--ov-ok) 25%, transparent); }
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
  }
  @media (max-width: 700px) {
    ha-card.ov { padding: 12px; }
    .odetail .dbox { width: 100vw; height: 100vh; max-height: none; border-radius: 0; }
    .ochain { grid-template-columns: minmax(0, 1fr); }
    .ostep:not(:last-child)::after { content: "↓"; right: auto; left: 50%; top: auto; bottom: -20px; transform: translateX(-50%); }
    .ocols { grid-template-columns: minmax(0, 1fr); }
  }
`;
