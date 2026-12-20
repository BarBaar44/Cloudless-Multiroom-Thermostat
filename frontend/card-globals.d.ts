// Types for the TypeScript check of the card (tsconfig.json, checkJs). The card is
// plain JavaScript (frontend/src, bundled without a type build), so these declare what
// Home Assistant's frontend provides and loosen a few DOM types the card relies on.

interface CustomCardEntry {
  type: string;
  name: string;
  description?: string;
  preview?: boolean;
  documentationURL?: string;
}

interface Window {
  customCards?: CustomCardEntry[];
  loadCardHelpers?: () => Promise<{ createCardElement(config: object): Promise<LovelaceCardElement> }>;
}

// A card made by the card helpers; its class can load its editor (and with it ha-form).
interface LovelaceCardElement extends HTMLElement {
  constructor: { getConfigElement(): Promise<HTMLElement> };
}

// Home Assistant's form element, created with document.createElement("ha-form").
interface HaFormElement extends HTMLElement {
  schema: unknown[];
  data: Record<string, unknown>;
  hass: unknown;
  computeLabel: (schema: { name: string; label?: string }) => string;
}

interface HTMLElementTagNameMap {
  "ha-form": HaFormElement;
}

// The card reads data-* attributes, styles and focus from querySelector results
// (typed Element) and sets `detail` on events it creates for Home Assistant.
interface Element {
  readonly dataset: DOMStringMap;
  readonly style: CSSStyleDeclaration;
  focus(options?: FocusOptions): void;
}

interface HTMLElement {
  disabled?: boolean;
}

interface Event {
  detail?: any;
}
