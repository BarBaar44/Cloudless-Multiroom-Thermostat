import { BOILER_SERIES } from "./boiler-model.js";
import { COLORS, PALETTE, SUN } from "./util.js";

export const STYLE = `
  :host {
${Object.values(COLORS)
  .map(([v, d]) => `    ${v}: ${d};`)
  .join("\n")}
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
  .rsched.excess { align-items: flex-start; }
  .rsched.excess, .rsched.excess .stext { white-space: normal; overflow: visible; }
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
  .rlane i.takes_excess_heat, .blegend i.takes_excess_heat { background: repeating-linear-gradient(90deg, var(--hc-heat) 0 2px, transparent 2px 5px); opacity: .7; }
  .rlane i.passenger, .blegend i.passenger { background: repeating-linear-gradient(135deg, var(--hc-heat) 0 3px, transparent 3px 6px); opacity: .7; }
  .blegend i.winner, .blegend i.calls_for_heat, .blegend i.passenger, .blegend i.takes_excess_heat { height: 10px; vertical-align: -1px; }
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
  .xalert { flex: none; width: 32px; height: 32px; border-radius: 50%; background: #ffd600; color: #1c1c1c; animation: xblink 1.2s ease-in-out infinite; }
  .xalert ha-icon { --mdc-icon-size: 20px; }
  @keyframes xblink { 0%, 55%, 100% { opacity: 1; } 75% { opacity: .15; } }
  @media (prefers-reduced-motion: reduce) { .xalert { animation: none; } }
  .xrooms { display: flex; flex-direction: column; gap: 4px; }
  .xmax { display: flex; align-items: center; gap: 8px; margin: 8px 0 10px 30px; }
  .xmax label { display: flex; align-items: center; gap: 8px; font-size: 13px; min-width: 0; }
  .xmax select, .xmax input { min-width: 0; height: 40px; box-sizing: border-box; font: inherit; font-size: 14px; background: var(--hc-soft); color: inherit; border: 1px solid transparent; border-radius: 10px; padding: 0 8px; }
  .xmax option { background: var(--card-background-color, #1c1c1c); color: var(--primary-text-color); }
  .xmax input { width: 64px; text-align: right; }
  .xmax[hidden], .xown[hidden], .xhot[hidden] { display: none; }
  .xhot { margin: 0 0 10px 30px; }
  .btn:disabled { opacity: .5; cursor: default; }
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
