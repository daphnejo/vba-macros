/*
 * MacroHub shared UI behaviour (previously copy-pasted into every template):
 * page loader, sidebar, flash messages, language menu, code copy, video player.
 * Every feature checks that its elements exist, so this file is safe on all pages.
 */
(function () {
    "use strict";

    var SIDEBAR_KEY = "sidebarCollapsed";
    var MOBILE_BREAKPOINT = 768;

    /* ---------- Page loader ---------- */
    function initLoader() {
        var loader = document.getElementById("loader-wrapper");
        if (!loader) {
            return;
        }
        window.addEventListener("load", function () {
            setTimeout(function () {
                loader.classList.add("fade-out");
                setTimeout(function () {
                    loader.style.display = "none";
                }, 500);
            }, 500);
        });
    }

    /* ---------- Sidebar ---------- */
    function initSidebar() {
        var sidebar = document.getElementById("sidebar");
        var mainContent = document.getElementById("mainContent");
        var toggleBtn = document.getElementById("sidebarToggleBtn");
        var overlay = document.getElementById("sidebarOverlay");
        if (!sidebar || !mainContent || !toggleBtn || !overlay) {
            return;
        }

        var isCollapsed = false;
        var isMobile = window.innerWidth <= MOBILE_BREAKPOINT;

        function setCollapsed(collapsed) {
            sidebar.classList.toggle("collapsed", collapsed);
            mainContent.classList.toggle("collapsed", collapsed);
            toggleBtn.classList.toggle("collapsed", collapsed);
        }

        function closeMobile() {
            sidebar.classList.remove("mobile-open");
            overlay.classList.remove("active");
            toggleBtn.setAttribute("aria-expanded", "false");
        }

        function checkMobile() {
            var wasMobile = isMobile;
            isMobile = window.innerWidth <= MOBILE_BREAKPOINT;
            if (isMobile && !wasMobile) {
                sidebar.classList.add("mobile-hidden");
                setCollapsed(false);
                closeMobile();
            } else if (!isMobile && wasMobile) {
                sidebar.classList.remove("mobile-hidden", "mobile-open");
                overlay.classList.remove("active");
                setCollapsed(isCollapsed);
            }
        }

        function toggleSidebar() {
            if (isMobile) {
                var open = !sidebar.classList.contains("mobile-open");
                sidebar.classList.toggle("mobile-open", open);
                overlay.classList.toggle("active", open);
                toggleBtn.setAttribute("aria-expanded", open ? "true" : "false");
            } else {
                isCollapsed = !isCollapsed;
                setCollapsed(isCollapsed);
                toggleBtn.setAttribute("aria-expanded", isCollapsed ? "false" : "true");
                try {
                    localStorage.setItem(SIDEBAR_KEY, String(isCollapsed));
                } catch (e) { /* ignore */ }
            }
        }

        toggleBtn.addEventListener("click", toggleSidebar);
        overlay.addEventListener("click", function () {
            if (isMobile) {
                closeMobile();
            }
        });
        window.addEventListener("resize", checkMobile);

        document.querySelectorAll(".sidebar-nav a").forEach(function (link) {
            link.addEventListener("click", function () {
                if (isMobile) {
                    closeMobile();
                }
            });
        });

        // Ctrl/Cmd + B toggles the sidebar
        document.addEventListener("keydown", function (e) {
            if ((e.ctrlKey || e.metaKey) && e.key === "b") {
                e.preventDefault();
                toggleSidebar();
            }
        });

        // Restore the saved desktop state
        var saved = null;
        try {
            saved = localStorage.getItem(SIDEBAR_KEY);
        } catch (e) { /* ignore */ }
        if (saved === "true" && !isMobile) {
            isCollapsed = true;
            setCollapsed(true);
        }
        if (isMobile) {
            sidebar.classList.add("mobile-hidden");
        }
        toggleBtn.setAttribute("aria-expanded", isMobile || isCollapsed ? "false" : "true");
    }

    /* ---------- Flash messages ---------- */
    function initMessages() {
        document.querySelectorAll(".messages-wrapper .alert").forEach(function (alert) {
            var close = alert.querySelector(".close-btn");
            function dismiss() {
                alert.style.opacity = "0";
                setTimeout(function () {
                    alert.remove();
                }, 500);
            }
            if (close) {
                close.addEventListener("click", dismiss);
            }
            setTimeout(dismiss, 6000);
        });
    }

    /* ---------- Language menu (<details> dropdown) ---------- */
    function initLanguageMenu() {
        var menus = document.querySelectorAll(".lang-menu");
        if (!menus.length) {
            return;
        }
        document.addEventListener("click", function (event) {
            menus.forEach(function (menu) {
                if (menu.open && !menu.contains(event.target)) {
                    menu.open = false;
                }
            });
        });
        document.addEventListener("keydown", function (event) {
            if (event.key !== "Escape") {
                return;
            }
            menus.forEach(function (menu) {
                if (menu.open) {
                    menu.open = false;
                    var summary = menu.querySelector("summary");
                    if (summary) {
                        summary.focus();
                    }
                }
            });
        });
    }

    /* ---------- Copy code buttons ---------- */
    function initCopyButtons() {
        document.querySelectorAll("[data-copy-target]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                var target = document.getElementById(btn.getAttribute("data-copy-target"));
                if (!target || !navigator.clipboard) {
                    return;
                }
                navigator.clipboard.writeText(target.textContent).then(function () {
                    var label = btn.querySelector("[data-copy-label]");
                    if (!label) {
                        return;
                    }
                    var original = label.textContent;
                    label.textContent = btn.getAttribute("data-copied-text") || original;
                    setTimeout(function () {
                        label.textContent = original;
                    }, 2000);
                });
            });
        });
    }

    /* ---------- Click-to-play video ---------- */
    function initVideoPlayers() {
        document.querySelectorAll("[data-embed-url]").forEach(function (trigger) {
            trigger.addEventListener("click", function () {
                var container = trigger.parentElement;
                var iframe = container.querySelector(".video-frame");
                if (!iframe) {
                    return;
                }
                iframe.src = trigger.getAttribute("data-embed-url");
                iframe.classList.add("is-visible");
                trigger.style.display = "none";
                iframe.focus();
            });
        });
    }

    /* ---------- Client-side check of the 6-digit verification code ---------- */
    function initCodeInput() {
        var input = document.querySelector("[data-code-input]");
        if (!input) {
            return;
        }
        var error = document.getElementById(input.getAttribute("aria-describedby"));
        var message = input.getAttribute("data-error-message") || "";
        var valid = function () {
            return /^\d{6}$/.test(input.value.trim());
        };
        input.addEventListener("input", function () {
            if (error) {
                error.textContent = valid() || !input.value ? "" : message;
            }
        });
        if (input.form) {
            input.form.addEventListener("submit", function (e) {
                if (!valid()) {
                    e.preventDefault();
                    if (error) {
                        error.textContent = message;
                    }
                    input.focus();
                }
            });
        }
    }

    initLoader();
    document.addEventListener("DOMContentLoaded", function () {
        initSidebar();
        initMessages();
        initLanguageMenu();
        initCopyButtons();
        initVideoPlayers();
        initCodeInput();
    });
})();
