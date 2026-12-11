/* ============================================================
   حديث الروح — منطق التطبيق والمشغّل والموشن جرافيك
   إعداد الراجي عفو ربه محمود مبارك سيد 01027775348
   ============================================================ */
(function () {
  "use strict";

  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const EP = window.HR.episodes;
  const PL = window.HR.program;

  /* ================= state ================= */
  const state = { key: "all", q: "", list: EP.slice(), current: null, speedIdx: 0, mode: "audio" };
  const SPEEDS = [1, 1.25, 1.5, 0.75];
  const PAGE = 30;          /* عدد البطاقات في كل دفعة */
  let shown = PAGE;         /* البطاقات المعروضة حالياً */
  let localIds = new Set(); /* معرّفات الحلقات التي لديها ملف صوتي محفوظ */

  const au = $("#au");
  const player = $("#player");
  const grid = $("#grid");
  const toastEl = $("#toast");

  /* ================= تنبيه ================= */
  let toastTimer = null;
  function toast(html) {
    toastEl.innerHTML = html;
    toastEl.hidden = false;
    requestAnimationFrame(() => toastEl.classList.add("show"));
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      toastEl.classList.remove("show");
      setTimeout(() => (toastEl.hidden = true), 400);
    }, 6000);
  }

  /* ================= IndexedDB (حفظ ملفات الصوت محلياً) ================= */
  function idb() {
    return new Promise((res, rej) => {
      const r = indexedDB.open("hadith-al-rooh", 1);
      r.onupgradeneeded = () => r.result.createObjectStore("audio", { keyPath: "id" });
      r.onsuccess = () => res(r.result);
      r.onerror = () => rej(r.error);
    });
  }
  async function dbPut(id, file) {
    const db = await idb();
    return new Promise((res, rej) => {
      const tx = db.transaction("audio", "readwrite");
      tx.objectStore("audio").put({ id, file, ts: Date.now() });
      tx.oncomplete = res;
      tx.onerror = () => rej(tx.error);
    });
  }
  async function dbGet(id) {
    try {
      const db = await idb();
      return await new Promise((res) => {
        const tx = db.transaction("audio", "readonly");
        const rq = tx.objectStore("audio").get(id);
        rq.onsuccess = () => res(rq.result || null);
        rq.onerror = () => res(null);
      });
    } catch (e) { return null; }
  }
  async function dbHas(id) {
    const rec = await dbGet(id);
    return !!(rec && rec.file);
  }

  /* جلب كل الملفات المحفوظة مرة واحدة (بدل استعلام لكل بطاقة) */
  async function loadLocalIds() {
    try {
      const db = await idb();
      const keys = await new Promise((res) => {
        const tx = db.transaction("audio", "readonly");
        const rq = tx.objectStore("audio").getAllKeys();
        rq.onsuccess = () => res(rq.result || []);
        rq.onerror = () => res([]);
      });
      localIds = new Set(keys);
    } catch (e) { localIds = new Set(); }
  }

  async function headOk(url) {
    try {
      const r = await fetch(url, { method: "HEAD" });
      return r.ok;
    } catch (e) { return false; }
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"]/g, (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  }

  /* ================= عرض الحلقات ================= */
  function applyFilter() {
    const q = state.q.trim();
    state.list = EP.filter((e) => {
      const okKey = state.key === "all" || e.key === state.key;
      const okQ = !q || (e.title + " " + e.scholar + " " + e.desc).includes(q);
      return okKey && okQ;
    });
    shown = PAGE;
    render();
  }

  function cardEl(e, i) {
    const card = document.createElement("article");
    card.className = "card";
    card.dataset.id = e.id;
    card.style.animationDelay = Math.min((i % PAGE) * 45, 500) + "ms";
    const yt = e.yt ? "https://www.youtube.com/watch?v=" + e.yt : PL.playlist;
    const badge = e.key === "tantawy" ? "طنطاوي" : e.key === "hashem" ? "أحمد عمر هاشم" : "علماء الأزهر";
    const saved = localIds.has(e.id);
    card.innerHTML =
      '<div class="card-top"><span class="num">EP ' + String(e.no).padStart(3, "0") + "</span>" +
      '<span class="badge">' + badge + '</span><span class="eq"><i></i><i></i><i></i><i></i><i></i></span></div>' +
      '<h3 class="c-title">' + esc(e.title) + "</h3>" +
      (e.scholar ? '<p class="c-scholar">🎙 ' + esc(e.scholar) + "</p>" : "") +
      (e.desc ? '<p class="c-desc">' + esc(e.desc) + "</p>" : "") +
      '<div class="c-meta"><span>⏱ ' + esc(e.dur) + '</span><span class="dot"></span><span>حديث الروح · ' + PL.channel + "</span></div>" +
      '<div class="c-actions">' +
      '<button class="b-play" type="button">▶ استماع</button>' +
      '<a class="b-src" href="' + yt + '" target="_blank" rel="noopener">المصدر الأصلي</a>' +
      '<button class="b-clip' + (saved ? " has" : "") + '" type="button" title="إرفاق ملف صوتي من جهازك">' + (saved ? "✓ محفوظ" : "📎") + "</button>" +
      "</div>";
    card.querySelector(".b-play").addEventListener("click", () => play(e.id));
    card.querySelector(".b-clip").addEventListener("click", () => pickFile(e.id));
    return card;
  }

  function moreBtn() {
    let b = $("#moreBtn");
    if (!b) {
      b = document.createElement("button");
      b.id = "moreBtn";
      b.className = "more";
      b.type = "button";
      b.addEventListener("click", () => { shown += PAGE; render(true); });
    }
    return b;
  }

  function render(append) {
    const list = state.list;
    $("#cnt").textContent = list.length + " حلقة";
    const from = append ? shown - PAGE : 0;
    const to = Math.min(shown, list.length);
    const frag = document.createDocumentFragment();
    for (let i = from; i < to; i++) frag.appendChild(cardEl(list[i], i));
    const more = moreBtn();
    if (!append) grid.innerHTML = "";
    grid.insertBefore(frag, more.parentNode === grid ? more : null);
    const rest = list.length - to;
    if (rest > 0) {
      more.textContent = "عرض المزيد — متبقي " + rest + " حلقة";
      if (more.parentNode !== grid) grid.appendChild(more);
    } else if (more.parentNode) {
      more.remove();
    }
    markPlaying();
  }

  function markPlaying() {
    $$(".card").forEach((c) => c.classList.toggle("playing", state.current && c.dataset.id === state.current.id));
  }

  /* ================= التشغيل ================= */
  let objUrl = null;
  async function resolveSrc(ep) {
    const rec = await dbGet(ep.id);
    if (rec && rec.file) {
      if (objUrl) URL.revokeObjectURL(objUrl);
      objUrl = URL.createObjectURL(rec.file);
      return { url: objUrl, local: true };
    }
    const path = "audio/" + ep.id + ".mp3";
    if (await headOk(path)) return { url: path, local: true };
    return null;
  }

  /* ================= التشغيل الصوتي من التسجيل الأصلي (يوتيوب) ================= */
  let ytApiP = null;      /* وعد تحميل مكتبة مشغّل يوتيوب */
  let ytPlayer = null;    /* كائن المشغّل */
  let ytReadyFlag = false;
  let ytTimer = null;     /* مؤقّت تحديث شريط التقدّم */

  function loadYtApi() {
    if (!ytApiP) {
      ytApiP = new Promise((res) => {
        const prev = window.onYouTubeIframeAPIReady;
        window.onYouTubeIframeAPIReady = function () {
          if (prev) prev();
          res(true);
        };
        const s = document.createElement("script");
        s.src = "https://www.youtube.com/iframe_api";
        s.onerror = function () { res(false); };
        document.head.appendChild(s);
        setTimeout(() => res(ytReadyFlag), 9000); /* مهلة تحميل */
      });
    }
    return ytApiP;
  }

  function ytStop() {
    clearInterval(ytTimer);
    ytTimer = null;
    if (ytPlayer && ytPlayer.stopVideo) {
      try { ytPlayer.stopVideo(); } catch (e) {}
    }
  }

  function ytTick() {
    clearInterval(ytTimer);
    ytTimer = setInterval(() => {
      if (state.mode !== "yt" || !ytPlayer || !ytPlayer.getDuration) return;
      let cur = 0, dur = 0;
      try { cur = ytPlayer.getCurrentTime() || 0; dur = ytPlayer.getDuration() || 0; } catch (e) { return; }
      if (dur) {
        $("#plFill").style.width = (cur / dur) * 100 + "%";
        $("#tCur").textContent = fmt(cur);
        $("#tDur").textContent = fmt(dur);
      }
    }, 500);
  }

  function ytPlay(videoId) {
    return loadYtApi().then((ok) => {
      if (!ok || !window.YT || !window.YT.Player) return false;
      if (ytPlayer && ytPlayer.loadVideoById) {
        ytPlayer.loadVideoById(videoId);
        return true;
      }
      return new Promise((res) => {
        const host = document.createElement("div");
        host.id = "ytHost";
        host.setAttribute("aria-hidden", "true");
        document.body.appendChild(host);
        ytPlayer = new window.YT.Player(host, {
          videoId: videoId,
          playerVars: { autoplay: 1, controls: 0, rel: 0, playsinline: 1 },
          events: {
            onReady: () => { ytReadyFlag = true; res(true); },
            onStateChange: (ev) => {
              if (!window.YT) return;
              const S = window.YT.PlayerState;
              if (ev.data === S.ENDED) { if (state.mode === "yt") step(1); }
              else if (ev.data === S.PLAYING) { $("#btnPlay").textContent = "⏸"; player.classList.add("on"); }
              else if (ev.data === S.PAUSED) { $("#btnPlay").textContent = "▶"; player.classList.remove("on"); }
            },
            onError: () => {
              if (state.mode !== "yt" || !state.current) return;
              const ep = state.current;
              const url = ep.yt ? "https://www.youtube.com/watch?v=" + ep.yt : PL.playlist;
              toast("تعذّر تشغيل التسجيل الأصلي للحلقة <b>«" + ep.title + "»</b>.<a href='" + url + "' target='_blank' rel='noopener'>افتحه على يوتيوب ⟩</a>");
            }
          }
        });
        setTimeout(() => res(ytReadyFlag), 7000);
      });
    });
  }

  async function play(id) {
    const ep = EP.find((e) => e.id === id);
    if (!ep) return;
    const src = await resolveSrc(ep);
    const ytUrl = ep.yt ? "https://www.youtube.com/watch?v=" + ep.yt : PL.playlist;

    function showPlayer() {
      player.hidden = false;
      player.classList.add("on");
      $("#plTitle").textContent = "EP " + String(ep.no).padStart(3, "0") + " · " + ep.title;
      $("#plSub").textContent = ep.scholar || "علماء الأزهر";
      $("#plSrc").href = ytUrl;
      markPlaying();
    }

    /* 1) يوجد ملف صوتي محلي → تشغيله مباشرة */
    if (src) {
      state.mode = "audio";
      ytStop();
      state.current = ep;
      au.src = src.url;
      au.playbackRate = SPEEDS[state.speedIdx];
      au.play().catch(() => {});
      showPlayer();
      $("#tDur").textContent = ep.dur;
      $("#btnPlay").textContent = "⏸";
      return;
    }

    /* 2) لا يوجد ملف محلي → تشغيل التسجيل الأصلي داخل التطبيق */
    if (!ep.yt) {
      toast("لم يُضف ملف صوتي للحلقة <b>«" + ep.title + "»</b> بعد.<br>ارفق الملف من جهازك 📎.<a href='" + ytUrl + "' target='_blank' rel='noopener'>فتح المصدر ⟩</a>");
      return;
    }
    state.mode = "yt";
    state.current = ep;
    au.pause(); au.removeAttribute("src"); au.load();
    showPlayer();
    $("#btnPlay").textContent = "⏸";
    $("#tCur").textContent = "0:00";
    $("#tDur").textContent = ep.dur || "—";
    $("#plFill").style.width = "0%";
    const started = await ytPlay(ep.yt);
    if (!started) {
      toast("تعذّر تحميل مشغّل يوتيوب (تحقق من الاتصال بالإنترنت).<a href='" + ytUrl + "' target='_blank' rel='noopener'>افتح التسجيل الأصلي ⟩</a>");
      return;
    }
    ytTick();
    toast("جارٍ تشغيل <b>التسجيل الأصلي</b> للحلقة من يوتيوب ✓ (أرفق ملفاً صوتياً 📎 لتشغيلها بدون إنترنت)");
    /* بعض المتصفحات تمنع التشغيل التلقائي — نذكّر المستخدم بزر التشغيل */
    setTimeout(() => {
      if (state.mode !== "yt" || state.current !== ep || !ytPlayer || !ytPlayer.getPlayerState) return;
      const S = window.YT && window.YT.PlayerState;
      if (ytPlayer.getPlayerState() !== (S ? S.PLAYING : 1)) {
        $("#btnPlay").textContent = "▶";
        player.classList.remove("on");
        toast("اضغط زر <b>▶</b> لبدء الصوت — منع المتصفح التشغيل التلقائي.");
      }
    }, 2500);
  }

  function step(dir) {
    if (!state.current) return;
    const idx = state.list.findIndex((e) => e.id === state.current.id);
    const arr = state.list.length ? state.list : EP;
    const i = idx < 0 ? 0 : idx;
    const next = arr[(i + dir + arr.length) % arr.length];
    if (next) play(next.id);
  }

  /* ================= رفع ملف صوتي ================= */
  let pendingId = null;
  function pickFile(id) {
    pendingId = id;
    $("#filePick").click();
  }
  $("#filePick").addEventListener("change", async (ev) => {
    const f = ev.target.files && ev.target.files[0];
    if (!f || !pendingId) return;
    try {
      await dbPut(pendingId, f);
      localIds.add(pendingId);
      const ep = EP.find((e) => e.id === pendingId);
      toast("تم حفظ ملف الصوت للحلقة <b>«" + (ep ? ep.title : pendingId) + "»</b> على جهازك ✓");
      render();
    } catch (e) {
      toast("تعذّر حفظ الملف على جهازك.");
    }
    ev.target.value = "";
    pendingId = null;
  });

  /* ================= أدوات التحكم ================= */
  $("#btnPlay").addEventListener("click", () => {
    if (!state.current) { if (state.list[0]) play(state.list[0].id); return; }
    if (state.mode === "yt") {
      if (!ytPlayer || !ytPlayer.getPlayerState) return;
      const S = window.YT && window.YT.PlayerState;
      const playing = ytPlayer.getPlayerState() === (S ? S.PLAYING : 1);
      if (playing) { ytPlayer.pauseVideo(); $("#btnPlay").textContent = "▶"; player.classList.remove("on"); }
      else { ytPlayer.playVideo(); $("#btnPlay").textContent = "⏸"; player.classList.add("on"); }
      return;
    }
    if (au.paused) { au.play(); $("#btnPlay").textContent = "⏸"; player.classList.add("on"); }
    else { au.pause(); $("#btnPlay").textContent = "▶"; player.classList.remove("on"); }
  });
  $("#btnPrev").addEventListener("click", () => step(-1));
  $("#btnNext").addEventListener("click", () => step(1));
  $("#btnClose").addEventListener("click", () => {
    ytStop();
    au.pause(); au.removeAttribute("src"); au.load();
    state.mode = "audio";
    state.current = null; player.hidden = true; markPlaying();
  });
  $("#btnSpeed").addEventListener("click", () => {
    if (state.mode === "yt") { toast("السرعة متاحة عند تشغيل ملف صوتي محلي فقط."); return; }
    state.speedIdx = (state.speedIdx + 1) % SPEEDS.length;
    au.playbackRate = SPEEDS[state.speedIdx];
    $("#btnSpeed").textContent = SPEEDS[state.speedIdx] + "×";
  });
  au.addEventListener("timeupdate", () => {
    if (state.mode !== "audio") return;
    const p = au.duration ? (au.currentTime / au.duration) * 100 : 0;
    $("#plFill").style.width = p + "%";
    $("#tCur").textContent = fmt(au.currentTime);
    if (au.duration) $("#tDur").textContent = fmt(au.duration);
  });
  au.addEventListener("ended", () => { if (state.mode === "audio") step(1); });
  au.addEventListener("play", () => { if (state.mode === "audio") { $("#btnPlay").textContent = "⏸"; player.classList.add("on"); } });
  au.addEventListener("pause", () => { if (state.mode === "audio") { $("#btnPlay").textContent = "▶"; player.classList.remove("on"); } });
  au.addEventListener("error", () => {
    if (state.mode !== "audio" || !state.current || !au.getAttribute("src")) return;
    const ep = state.current;
    const yt = ep.yt ? "https://www.youtube.com/watch?v=" + ep.yt : PL.playlist;
    toast("تعذّر تشغيل الملف الصوتي للحلقة <b>«" + ep.title + "»</b>.<a href='" + yt + "' target='_blank' rel='noopener'>افتح التسجيل الأصلي ⟩</a>");
  });
  $("#plProgress").addEventListener("click", (ev) => {
    const r = ev.currentTarget.getBoundingClientRect();
    const ratio = 1 - (ev.clientX - r.left) / r.width; /* RTL */
    if (state.mode === "yt") {
      if (!ytPlayer || !ytPlayer.getDuration) return;
      const dur = ytPlayer.getDuration() || 0;
      if (dur) ytPlayer.seekTo(Math.max(0, Math.min(1, ratio)) * dur, true);
      return;
    }
    if (!au.duration) return;
    au.currentTime = Math.max(0, Math.min(1, ratio)) * au.duration;
  });
  function fmt(s) {
    if (!isFinite(s)) return "0:00";
    const m = Math.floor(s / 60), r = Math.floor(s % 60);
    return m + ":" + String(r).padStart(2, "0");
  }

  /* ================= الفلاتر والبحث ================= */
  $("#chips").addEventListener("click", (ev) => {
    const b = ev.target.closest(".chip");
    if (!b) return;
    $$(".chip").forEach((c) => c.classList.remove("active"));
    b.classList.add("active");
    state.key = b.dataset.key;
    applyFilter();
  });
  let qTimer = null;
  $("#q").addEventListener("input", (ev) => {
    state.q = ev.target.value;
    clearTimeout(qTimer);
    qTimer = setTimeout(applyFilter, 180); /* تأخير بسيط لتحسين الأداء مع 691 حلقة */
  });
  $("#playAll").addEventListener("click", () => { if (state.list[0]) play(state.list[0].id); });

  document.addEventListener("keydown", (ev) => {
    if (ev.target.matches("input,textarea")) return;
    if (ev.code === "Space") { ev.preventDefault(); $("#btnPlay").click(); }
    if (ev.code === "ArrowLeft") step(1);
    if (ev.code === "ArrowRight") step(-1);
  });

  /* ================= الموشن جرافيك: جسيمات الخلفية ================= */
  const canvas = $("#fx");
  const ctx = canvas.getContext("2d");
  let parts = [], raf = null, W = 0, H = 0;
  function sizeFx() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = canvas.clientWidth; H = canvas.clientHeight;
    canvas.width = W * dpr; canvas.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const n = Math.min(90, Math.round((W * H) / 16000));
    parts = Array.from({ length: n }, () => ({
      x: Math.random() * W, y: Math.random() * H,
      vx: (Math.random() - .5) * .35, vy: (Math.random() - .5) * .35,
      r: Math.random() * 1.8 + .6,
      c: Math.random() < .5 ? "233,196,106" : "55,200,180",
      a: Math.random() * .5 + .25
    }));
  }
  function drawFx() {
    ctx.clearRect(0, 0, W, H);
    for (let i = 0; i < parts.length; i++) {
      const p = parts[i];
      p.x += p.vx; p.y += p.vy;
      if (p.x < 0 || p.x > W) p.vx *= -1;
      if (p.y < 0 || p.y > H) p.vy *= -1;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.284);
      ctx.fillStyle = "rgba(" + p.c + "," + p.a + ")"; ctx.fill();
      for (let j = i + 1; j < parts.length; j++) {
        const q = parts[j], dx = p.x - q.x, dy = p.y - q.y, d2 = dx * dx + dy * dy;
        if (d2 < 15000) {
          ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(q.x, q.y);
          ctx.strokeStyle = "rgba(233,196,106," + (0.10 * (1 - d2 / 15000)) + ")";
          ctx.lineWidth = .7; ctx.stroke();
        }
      }
    }
    raf = requestAnimationFrame(drawFx);
  }

  /* ================= شاشة الافتتاح ================= */
  function endIntro() {
    const el = $("#intro");
    if (!el || el.classList.contains("done")) return;
    el.classList.add("done");
    if (raf) cancelAnimationFrame(raf);
    setTimeout(() => el.remove(), 1000);
  }
  $("#skipIntro").addEventListener("click", endIntro);
  setTimeout(endIntro, 5200);

  /* ================= Service Worker (يعمل بلا إنترنت) ================= */
  if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
    navigator.serviceWorker.register("sw.js").catch(() => {});
  }

  /* ================= بدء التشغيل ================= */
  sizeFx(); drawFx();
  window.addEventListener("resize", () => { if ($("#intro")) sizeFx(); });
  loadLocalIds().finally(applyFilter);
})();
