// The card in a made-up browser: node --test tests/card/card.test.mjs (it needs the jsdom package)
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { afterEach, beforeEach, test } from "node:test";
import { JSDOM } from "jsdom";

const SOURCE = readFileSync(new URL("../../custom_components/csomagfigyelo/frontend/csomagfigyelo-card.js", import.meta.url), "utf8");
let window, calls, visibility, version = 0;

beforeEach(() => {
  ({ window } = new JSDOM("<body></body>", { runScripts: "outside-only" }));
  window.eval(SOURCE);
  calls = [];
  visibility = [];
  window.document.body.addEventListener("card-visibility-changed", (e) => visibility.push(e.detail.value));
});
afterEach(() => {
  window.document.body.replaceChildren(); // stops the timer of the card
  window.close();
});

const parcel = (id, allapot, more = {}) => ({
  id, allapot, allapot_szoveg: allapot, futar: "GLS", futar_kod: "gls", felado: `Bolt ${id}`, nap: "", tol: "", ig: "", idoablak: "",
  kesik: false, hely: "", cim: "", hatarido: "", utanvet: 0, kovetes: "", postafiokok: [], ...more,
});

function hass(parcels, sent = []) {
  const states = {}, entities = {};
  for (const [key, items] of [["parcels", parcels], ["sent", sent]]) {
    const id = `sensor.${key}`;
    states[id] = { entity_id: id, state: String(items.length), last_updated: String(version++), attributes: { csomagok: items } };
    entities[id] = { entity_id: id, platform: "csomagfigyelo", translation_key: key };
  }
  return { states, entities, callService: (...args) => calls.push(args) };
}

function card(config, data) {
  const element = window.document.createElement("csomagfigyelo-card");
  element.setConfig({ type: "custom:csomagfigyelo-card", ...config });
  window.document.body.append(element);
  element.hass = data;
  return element;
}

const all = (element, selector) => [...element.shadowRoot.querySelectorAll(selector)];

test("every state is shown, and those not delivered can be taken off", () => {
  const states = ["bejelentve", "uton", "ma_erkezik", "atveheto", "kezbesitve"];
  const element = card({}, hass(states.map((s, i) => parcel(String(i), s))));
  assert.equal(all(element, ".row").length, 5);
  assert.deepEqual(all(element, "[data-done]").map((b) => [b.dataset.done, b.title]), [
    ["0", "Levétel a listáról"], ["1", "Levétel a listáról"], ["2", "Átvettem"], ["3", "Átvettem"],
  ]);
  all(element, "[data-done]")[1].click();
  assert.equal(JSON.stringify(calls), JSON.stringify([["csomagfigyelo", "atvettem", { id: "1" }]]));
});

test("a mail cannot put HTML on the dashboard", () => {
  const evil = '<img src=x onerror="alert(1)">';
  const element = card({ title: evil }, hass([
    parcel(evil, "atveheto", { felado: evil, hely: evil, kod: evil }), parcel("2", "ma_erkezik", { felado: evil, tol: "10:00", ig: "12:00", idoablak: evil }),
  ]));
  assert.equal(all(element, "img").length, 0);
  assert.ok(element.shadowRoot.textContent.includes(evil));
});

test("the number can be copied, also where the browser has no clipboard", async () => {
  const copied = [];
  const element = card({}, hass([parcel("1000000001", "uton"), parcel("foxpost-uzenet-1", "atveheto", { futar_kod: "foxpost" })], [parcel("2000000002", "feladva", { targy: "Kesztyű" })]));
  const buttons = all(element, "[data-copy]");
  assert.deepEqual(buttons.map((b) => b.textContent), ["1000000001", "2000000002"]); // not the made-up id
  const click = async (button) => { button.click(); await new Promise((done) => setTimeout(done, 10)); };
  window.document.execCommand = () => { copied.push(element.shadowRoot.querySelector("textarea").value); return true; };
  await click(buttons[0]);
  window.navigator.clipboard = { writeText: async (text) => copied.push(text) };
  await click(buttons[1]);
  assert.deepEqual(copied, ["1000000001", "2000000002"]);
  assert.equal(all(element, ".copied").length, 2);
  assert.equal(all(element, "textarea").length, 0);
});

test("the parcels of the chosen mailbox only", () => {
  const data = hass([parcel("1", "uton", { postafiokok: ["en@x"] }), parcel("2", "uton", { postafiokok: ["te@x"] }), parcel("3", "uton")]);
  assert.equal(all(card({ mailboxes: ["en@x"] }, data), ".row").length, 1);
  assert.equal(all(card({}, data), ".row").length, 3);
});

test("the empty card is hidden, except in the editor", () => {
  const element = card({ hide_empty: true }, hass([]));
  assert.equal(element.hidden, true);
  element.preview = true;
  assert.equal(element.hidden, false);
  element.preview = false;
  assert.equal(element.hidden, true);
  element.hass = hass([parcel("1", "uton")]);
  assert.equal(element.hidden, false);
  assert.deepEqual(visibility, [false, true, false, true]);
  assert.equal(card({}, hass([])).hidden, false);
});

test("it can be drawn before the integration is ready", () => {
  const element = card({}, { states: {}, entities: {} });
  assert.ok(element.shadowRoot.textContent.includes("Nincs beállítva"));
});
