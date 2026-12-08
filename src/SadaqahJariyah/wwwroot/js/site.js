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
    // Repeat engine for memorisation: plays [from..to] from the list, repeating
    // each ayah `ayahRepeat` times (0 = forever), making `passes` passes over the
    // range (0 = forever), optionally pausing `gapMs` after each ayah for the
    // listener to recite back. Defaults reproduce plain sequential playback.
    const player = new Audio();
    player.preload = "auto";
    // Preloads the next ayah so the join between ayat is as tight as the browser
    // allows (tarbit): the next file is already buffered when this one ends.
    const pre = new Audio();
    pre.preload = "auto";
    pre.muted = true;

    let list = [];
    let ref = null;
    let active = false;
    let opt = { from: 0, to: 0, ayahRepeat: 1, passes: 1, gapMs: 0 };
    let idx = 0;
    let ayahPlayed = 0;
    let passesDone = 0;
    let gapTimer = null;
    let lastEndAt = 0;
    let lastGapMs = null;

    function clamp(v, lo, hi) {
        v = Math.round(Number(v) || 0);
        return Math.max(lo, Math.min(hi, v));
    }

    function count(v) {
        // 0 is meaningful here ("forever"), so it must not fall back to 1.
        return Number(v) === 0 ? 0 : Math.max(1, Math.round(Number(v) || 1));
    }

    function play(urls, startIndex, dotnetRef) {
        playRange(urls, { from: startIndex || 0 }, dotnetRef);
    }

    function playRange(urls, options, dotnetRef) {
        stop();
        list = urls || [];
        if (!list.length) return;
        ref = dotnetRef || null;
        opt = Object.assign({ from: 0, to: list.length - 1, ayahRepeat: 1, passes: 1, gapMs: 0 }, options || {});
        opt.from = clamp(opt.from, 0, list.length - 1);
        opt.to = clamp(opt.to, opt.from, list.length - 1);
        opt.ayahRepeat = count(opt.ayahRepeat);
        opt.passes = count(opt.passes);
        opt.gapMs = Math.max(0, Math.round(Number(opt.gapMs) || 0));
        idx = opt.from;
        ayahPlayed = 0;
        passesDone = 0;
        active = true;
        start();
    }

    function nextIndex() {
        if (idx < opt.to) return idx + 1;
        if (opt.passes === 0 || passesDone + 1 < opt.passes) return opt.from;
        return null;
    }

    function start() {
        if (!active) return;
        if (lastEndAt) {
            // How tight the join between two ayat actually was.
            lastGapMs = Math.round(performance.now() - lastEndAt);
            lastEndAt = 0;
        }
        player.src = list[idx];
        const p = player.play();
        if (p && p.catch) p.catch(() => { });
        notify("OnAyahChanged", idx);
        player.onended = onEnded;
        const nxt = nextIndex();
        if (nxt !== null && list[nxt]) {
            try {
                pre.src = list[nxt];
                pre.load();
            } catch (e) { }
        }
    }

    function onEnded() {
        if (!active) return;
        lastEndAt = performance.now();
        ayahPlayed += 1;
        if (opt.ayahRepeat === 0 || ayahPlayed < opt.ayahRepeat) {
            start();
            return;
        }
        ayahPlayed = 0;
        if (idx < opt.to) {
            idx += 1;
            advance();
            return;
        }
        passesDone += 1;
        if (opt.passes === 0 || passesDone < opt.passes) {
            idx = opt.from;
            notify("OnPass", passesDone);
            advance();
            return;
        }
        finish();
    }

    function advance() {
        if (opt.gapMs > 0) {
            notify("OnGap", Math.round(opt.gapMs / 1000));
            gapTimer = setTimeout(function () {
                gapTimer = null;
                start();
            }, opt.gapMs);
            return;
        }
        start();
    }

    function finish() {
        active = false;
        player.onended = null;
        if (gapTimer) { clearTimeout(gapTimer); gapTimer = null; }
        try { player.pause(); } catch (e) { }
        notify("OnPlaybackEnded", -1);
    }

    function notify(method, arg) {
        if (ref) {
            try { ref.invokeMethodAsync(method, arg); } catch (e) { }
        }
    }

    function stop() {
        active = false;
        if (gapTimer) { clearTimeout(gapTimer); gapTimer = null; }
        try { player.pause(); } catch (e) { }
        player.onended = null;
        try { player.removeAttribute("src"); } catch (e) { }
        try { pre.removeAttribute("src"); } catch (e) { }
    }

    function pause() {
        active = false;
        if (gapTimer) { clearTimeout(gapTimer); gapTimer = null; }
        try { player.pause(); } catch (e) { }
    }

    function isPlaying() {
        return active && !player.paused;
    }

    function setVolume(v) {
        player.volume = Math.max(0, Math.min(1, v));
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
            gapMs: opt.gapMs,
            ayahPlayed: ayahPlayed,
            passesDone: passesDone,
            lastGapMs: lastGapMs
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

    // ---------- tafsir audio (synthesised, one file per ayah) ----------
    // A single shared element: starting another ayah stops the previous one, and
    // the button that is playing carries .playing so the UI can show the state.
    const tafsirAudio = new Audio();
    tafsirAudio.preload = "none";
    let tafsirBtn = null;
    let tafsirManifest = null;

    function tafsirUrl(surah, ayah) {
        const s = String(surah).padStart(3, "0");
        const a = String(ayah).padStart(3, "0");
        return new URL("audio/tafsir/" + s + "/" + a + ".ogg", document.baseURI).href;
    }

    async function tafsirAyat(surah) {
        if (!tafsirManifest) {
            try {
                const r = await fetch(new URL("data/tafsir-audio.json", document.baseURI).href);
                tafsirManifest = r.ok ? await r.json() : {};
            } catch (e) { tafsirManifest = {}; }
        }
        const spans = tafsirManifest[String(surah)] || [];
        const ayat = [];
        for (const span of spans) {
            if (Array.isArray(span)) {
                for (let a = span[0]; a <= span[1]; a++) ayat.push(a);
            } else {
                ayat.push(span);
            }
        }
        return ayat;
    }

    // The Muyassar groups short ayat: the audio for a group lives on its first ayah.
    function tafsirStart(surah, ayah) {
        const spans = (tafsirManifest && tafsirManifest[String(surah)]) || [];
        for (const span of spans) {
            if (Array.isArray(span) && ayah >= span[0] && ayah <= span[1]) return span[0];
        }
        return ayah;
    }

    function tafsirLabel(btn, playing) {
        btn.textContent = playing ? "إيقاف" : (btn.dataset.label || "اسمع التفسير");
        btn.classList.toggle("playing", playing);
    }

    function playTafsir(btn, surah, ayah) {
        if (!btn) return;
        const url = tafsirUrl(surah, tafsirStart(surah, ayah));
        const same = tafsirBtn === btn && tafsirAudio.src === url;
        if (same && !tafsirAudio.paused) { tafsirAudio.pause(); return; }
        if (tafsirBtn && tafsirBtn !== btn) tafsirLabel(tafsirBtn, false);
        tafsirAudio.pause();
        tafsirAudio.src = url;
        tafsirBtn = btn;
        tafsirLabel(btn, true);
        tafsirAudio.play().catch(function () { tafsirLabel(btn, false); });
    }

    tafsirAudio.addEventListener("ended", function () {
        if (tafsirBtn) tafsirLabel(tafsirBtn, false);
        tafsirBtn = null;
    });
    tafsirAudio.addEventListener("pause", function () {
        if (tafsirBtn) tafsirLabel(tafsirBtn, false);
    });

    // A short vibration on each tasbih tap, where the phone supports it.
    function tasbihTick() {
        try {
            if (navigator.vibrate) navigator.vibrate(12);
        } catch (e) { }
    }

    return { get, set, remove, play, playRange, stop, pause, isPlaying, setVolume, progress, copy, scrollToId, scrollTop, tafsirAyat, playTafsir, tasbihTick };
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
