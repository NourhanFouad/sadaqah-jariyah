// Site helpers: preferences in localStorage, audio playback, small UI utilities.
window.aj = (function () {
    const PREFIX = "aj:";

    function get(key, fallback) {
        try {
            const v = localStorage.getItem(PREFIX + key);
            return v === null ? fallback : JSON.parse(v);
        } catch (e) {
            return fallback;
        }
    }

    function set(key, value) {
        try {
            localStorage.setItem(PREFIX + key, JSON.stringify(value));
        } catch (e) { /* private mode */ }
    }

    function remove(key) {
        try { localStorage.removeItem(PREFIX + key); } catch (e) { }
    }

    // ---------- audio ----------
    const audio = new Audio();
    audio.preload = "none";
    let list = [];
    let idx = 0;
    let ref = null;
    let active = false;

    function play(urls, startIndex, dotnetRef) {
        stop();
        list = urls || [];
        idx = Math.max(0, startIndex || 0);
        ref = dotnetRef;
        active = true;
        current();
    }

    function current() {
        if (!active) return;
        if (idx >= list.length) {
            stop();
            notify("OnPlaybackEnded", -1);
            return;
        }
        audio.src = list[idx];
        const p = audio.play();
        if (p && p.catch) p.catch(() => { });
        notify("OnAyahChanged", idx);
        audio.onended = function () {
            if (!active) return;
            idx += 1;
            current();
        };
    }

    function notify(method, arg) {
        if (ref) {
            try { ref.invokeMethodAsync(method, arg); } catch (e) { }
        }
    }

    function stop() {
        active = false;
        try { audio.pause(); } catch (e) { }
        audio.onended = null;
        try { audio.removeAttribute("src"); } catch (e) { }
    }

    function pause() {
        active = false;
        try { audio.pause(); } catch (e) { }
    }

    function isPlaying() {
        return active && !audio.paused;
    }

    function setVolume(v) {
        audio.volume = Math.max(0, Math.min(1, v));
    }

    // ---------- misc ----------
    function copy(text) {
        if (navigator.clipboard && navigator.clipboard.writeText) {
            return navigator.clipboard.writeText(text);
        }
        const ta = document.createElement("textarea");
        ta.value = text;
        document.body.appendChild(ta);
        ta.select();
        try { document.execCommand("copy"); } catch (e) { }
        document.body.removeChild(ta);
        return Promise.resolve();
    }

    function scrollToId(id) {
        const el = document.getElementById(id);
        if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    function scrollTop() {
        window.scrollTo({ top: 0, behavior: "smooth" });
    }

    return { get, set, remove, play, stop, pause, isPlaying, setVolume, copy, scrollToId, scrollTop };
})();

// ---------- install (PWA) ----------
window.ajInstall = {
    canPrompt: function () { return !!window.__ajInstall; },
    prompt: async function () {
        if (!window.__ajInstall) return "unavailable";
        window.__ajInstall.prompt();
        const choice = await window.__ajInstall.userChoice;
        window.__ajInstall = null;
        return choice && choice.outcome ? choice.outcome : "dismissed";
    },
    isStandalone: function () {
        return window.matchMedia('(display-mode: standalone)').matches ||
            window.navigator.standalone === true;
    },
    isIos: function () {
        var ua = window.navigator.userAgent || "";
        return /iPad|iPhone|iPod/.test(ua) && !window.MSStream;
    }
};
