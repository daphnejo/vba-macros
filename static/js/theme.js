/*
 * MacroHub theme manager.
 *
 * Loaded synchronously in <head> (before the stylesheets are applied) so the
 * correct theme is set before the first paint — no flash of the wrong theme.
 *
 * Priority: explicit user choice (localStorage) > OS preference (prefers-color-scheme).
 */
(function () {
    "use strict";

    var STORAGE_KEY = "macrohub-theme";
    var THEMES = ["light", "dark"];
    var root = document.documentElement;
    var media = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

    function readStoredTheme() {
        try {
            var value = window.localStorage.getItem(STORAGE_KEY);
            return THEMES.indexOf(value) !== -1 ? value : null;
        } catch (e) {
            return null; // storage disabled (private mode, strict settings)
        }
    }

    function storeTheme(theme) {
        try {
            window.localStorage.setItem(STORAGE_KEY, theme);
        } catch (e) { /* ignore */ }
    }

    function systemTheme() {
        return media && media.matches ? "dark" : "light";
    }

    function currentTheme() {
        return root.getAttribute("data-theme") === "dark" ? "dark" : "light";
    }

    function updateToggles(theme) {
        var toggles = document.querySelectorAll("[data-theme-toggle]");
        for (var i = 0; i < toggles.length; i++) {
            var btn = toggles[i];
            var isDark = theme === "dark";
            // aria-pressed = "dark mode is on"
            btn.setAttribute("aria-pressed", isDark ? "true" : "false");
            var label = isDark ? btn.getAttribute("data-label-light") : btn.getAttribute("data-label-dark");
            if (label) {
                btn.setAttribute("aria-label", label);
                btn.setAttribute("title", label);
            }
        }
    }

    function applyTheme(theme) {
        root.setAttribute("data-theme", theme);
        updateToggles(theme);
    }

    // 1) Apply immediately (runs while <head> is parsed).
    applyTheme(readStoredTheme() || systemTheme());

    // 2) Follow OS changes only while the user has not chosen explicitly.
    if (media) {
        var onSystemChange = function () {
            if (!readStoredTheme()) {
                applyTheme(systemTheme());
            }
        };
        if (media.addEventListener) {
            media.addEventListener("change", onSystemChange);
        } else if (media.addListener) {
            media.addListener(onSystemChange);
        }
    }

    // 3) Keep several open tabs in sync.
    window.addEventListener("storage", function (event) {
        if (event.key === STORAGE_KEY) {
            applyTheme(readStoredTheme() || systemTheme());
        }
    });

    // 4) Wire up toggle buttons once the DOM is ready.
    document.addEventListener("DOMContentLoaded", function () {
        updateToggles(currentTheme());
        document.addEventListener("click", function (event) {
            var btn = event.target.closest ? event.target.closest("[data-theme-toggle]") : null;
            if (!btn) {
                return;
            }
            var next = currentTheme() === "dark" ? "light" : "dark";
            storeTheme(next);
            applyTheme(next);
        });
    });

    window.MacroHubTheme = {
        get: currentTheme,
        set: function (theme) {
            if (THEMES.indexOf(theme) === -1) {
                return;
            }
            storeTheme(theme);
            applyTheme(theme);
        }
    };
})();
