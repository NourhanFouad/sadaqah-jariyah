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
    // A small repeat engine: it plays [from..to] from the current list, repeats
    // each ayah `ayahRepeat` times (0 = forever) and makes `passes` passes over
    // the range (0 = forever). Defaults reproduce plain sequential playback.
    const audio = new Audio();
    audio.preload = "none";
    let list = [];
    let ref = null;
    let active = false;
    let opt = { from: 0, to: 0, ayahRepeat: 1, passes: 1 };
    let idx = 0;
    let ayahPlayed = 0;
    let passesDone = 0;

    function clamp(v, lo, hi) {
        v = Math.round(Number(v) || 0);
        return Math.max(lo, Math.min(hi, v));
    }

    function play(urls, startIndex, dotnetRef) {
        playRange(urls, { from: startIndex || 0 }, dotnetRef);
    }

    function playRange(urls, options, dotnetRef) {
        stop();
        list = urls || [];
        if (!list.length) return;
        ref = dotnetRef || null;
        opt = Object.assign({ from: 0, to: list.length - 1, ayahRepeat: 1, passes: 1 }, options || {});
        opt.from = clamp(opt.from, 0, list.length - 1);
        opt.to = clamp(opt.to, opt.from, list.length - 1);
        opt.ayahRepeat = Math.max(0, Math.round(Number(opt.ayahRepeat) || 1));
        opt.passes = Math.max(0, Math.round(Number(opt.passes) || 1));
        idx = opt.from;
        ayahPlayed = 0;
        passesDone = 0;
        active = true;
        start();
    }

    function start() {
        if (!active) return;
        audio.src = list[idx];
        const p = audio.play();
        if (p && p.catch) p.catch(() => { });
        notify("OnAyahChanged", idx);
        audio.onended = onEnded;
    }

    function onEnded() {
        if (!active) return;
        ayahPlayed += 1;
        // 0 means "keep repeating this ayah"; anything else is a fixed count.
        if (opt.ayahRepeat === 0 || ayahPlayed < opt.ayahRepeat) {
            start();
            return;
        }
        ayahPlayed = 0;
        if (idx < opt.to) {
            idx += 1;
            start();
            return;
        }
        passesDone += 1;
        if (opt.passes === 0 || passesDone < opt.passes) {
            idx = opt.from;
            start();
            return;
        }
        finish();
    }

    function finish() {
        active = false;
        audio.onended = null;
        try { audio.pause(); } catch (e) { }
        notify("OnPlaybackEnded", -1);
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

    // Where the repeat engine is right now; used by the UI and for testing.
    function progress() {
        return {
            active: active,
            index: idx,
            from: opt.from,
            to: opt.to,
            ayahRepeat: opt.ayahRepeat,
            passes: opt.passes,
            ayahPlayed: ayahPlayed,
            passesDone: passesDone
        };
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

    return { get, set, remove, play, playRange, stop, pause, isPlaying, setVolume, progress, copy, scrollToId, scrollTop };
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
