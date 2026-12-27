// The card's methods live in one module per part of the card (src/*.js, #374) and are copied
// onto HeatingControlCard's prototype in src/card.js. This tells the TypeScript check, so
// `this` in every part knows the methods of all the others.
import type { BoilerMixin } from "./src/boiler.js";
import type { DialogsMixin } from "./src/dialogs.js";
import type { ExcessMixin } from "./src/excess.js";
import type { LearningMixin } from "./src/learning.js";
import type { PresetsMixin } from "./src/presets.js";
import type { RowsMixin } from "./src/rows.js";
import type { ScheduleDragMixin } from "./src/schedule-drag.js";
import type { ScheduleEditorMixin } from "./src/schedule-editor.js";
import type { ScheduleListMixin } from "./src/schedule-list.js";
import type { ShadowMixin } from "./src/shadow.js";
import type { TodayMixin } from "./src/today.js";

type Methods<T> = Pick<T, keyof T>;

declare module "./src/card.js" {
  interface HeatingControlCard
    extends
      Methods<typeof BoilerMixin>,
      Methods<typeof DialogsMixin>,
      Methods<typeof ExcessMixin>,
      Methods<typeof LearningMixin>,
      Methods<typeof PresetsMixin>,
      Methods<typeof RowsMixin>,
      Methods<typeof ScheduleDragMixin>,
      Methods<typeof ScheduleEditorMixin>,
      Methods<typeof ScheduleListMixin>,
      Methods<typeof ShadowMixin>,
      Methods<typeof TodayMixin> {
    // State that the parts set on the card (first assigned outside the constructor).
    _boilerAt: any;
    _boilerHide: any;
    _boilerHist: any;
    _boilerIds: any;
    _boilerKey: any;
    _boilerPick: any;
    _boilerView: any;
    _dlg: any;
    _dragEnd: any;
    _ed: any;
    _histKey: any;
    _history: any;
    _learnDetail: any;
    _learnRanges: any;
    _learnZoom: any;
    _learnKey: any;
    _pd: any;
    _shadowKey: any;
    _single: any;
    _todayKey: any;
    _weekKey: any;
    _weekRoom: any;
  }
}
