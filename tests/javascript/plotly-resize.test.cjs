// Run with: node --test tests/javascript/plotly-resize.test.cjs
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { test } = require("node:test");
const vm = require("node:vm");

const source = readFileSync(`${__dirname}/../../docs/assets/plotly-resize.js`, "utf8");

function page(plots) {
    const listeners = new Map();
    const resized = [];
    const context = {
        document: { addEventListener(type, handler, options) {
            listeners.set(type, { handler, capture: options === true || options?.capture === true });
        } },
        requestAnimationFrame() { assert.fail("Tab sizing must finish before the next paint"); },
        window: { Plotly: { relayout(plot, update) {
            assert.equal(update.autosize, true);
            assert.deepEqual(Object.keys(update), ["autosize"]);
            resized.push(plot);
        } } },
    };
    vm.runInNewContext(source, context);
    return {
        context, resized,
        change(isTab = true) {
            listeners.get("change").handler({ target: {
                matches: selector => {
                    assert.equal(selector, '.tabbed-set > input[type="radio"]');
                    return isTab;
                },
                parentElement: { querySelectorAll: () => plots },
            } });
        },
        toggle(open) {
            const listener = listeners.get("toggle");
            assert.ok(listener.capture, "A document listener must capture non-bubbling toggle events");
            listener.handler({ target: {
                open,
                matches: selector => selector === "details",
                querySelectorAll: () => plots,
            } });
        },
    };
}

test("a tab switch sizes plots immediately and skips hidden or unloaded plots", () => {
    const visible = { _fullLayout: {}, clientWidth: 300, clientHeight: 250 };
    const nestedHidden = { _fullLayout: {}, clientWidth: 0, clientHeight: 0 };
    const unloaded = { clientWidth: 300, clientHeight: 250 };
    const current = page([visible, nestedHidden, unloaded]);

    current.change();
    assert.deepEqual(current.resized, [visible]);

    // Switching to a nested tab makes its plot eligible too.
    visible.clientWidth = 0;
    Object.assign(nestedHidden, { clientWidth: 300, clientHeight: 250 });
    current.change();
    assert.deepEqual(current.resized, [visible, nestedHidden]);
});

test("other form changes do not resize plots", () => {
    const current = page([{ _fullLayout: {}, clientWidth: 300, clientHeight: 250 }]);
    current.change(false);
    assert.deepEqual(current.resized, []);
});

test("opening a details section resizes its visible plot once and closing it skips resizing", () => {
    const visible = { _fullLayout: {}, clientWidth: 300, clientHeight: 250 };
    const current = page([visible]);

    current.toggle(true);
    assert.deepEqual(current.resized, [visible]);
    current.toggle(false);
    assert.deepEqual(current.resized, [visible]);
});

test("tabs remain usable when Plotly has not loaded", () => {
    const current = page([{ _fullLayout: {}, clientWidth: 300, clientHeight: 250 }]);
    delete current.context.window.Plotly;
    assert.doesNotThrow(() => current.change());
});
