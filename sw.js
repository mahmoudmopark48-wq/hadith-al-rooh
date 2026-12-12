/* حديث الروح — Service Worker : يعمل البرنامج بدون إنترنت */
const CACHE = "hadith-al-rooh-v11";
const CORE = [
  "./",
  "./index.html",
  "./style.css",
  "./app.js",
  "./episodes.js",
  "./manifest.webmanifest",
  "./icon.svg"
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE)
      /* no-cache: نتحقق من أحدث نسخة عند كل تحديث حتى لا تُخزَّن ملفات قديمة */
      .then((c) => c.addAll(CORE.map((u) => new Request(u, { cache: "no-cache" }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  if (e.request.cache === "no-store") return; /* طلبات فحص التحديث — للشبكة مباشرة */
  let same = false;
  try { same = new URL(e.request.url).origin === location.origin; } catch (err) { return; }
  e.respondWith(
    caches.match(e.request).then((hit) => {
      if (hit) return hit;
      /* same-origin: نتحقق من الخادم حتى لا يُخزَّن نسخة قديمة من كاش المتصفح */
      const opts = same ? { cache: "no-cache" } : undefined;
      return fetch(e.request, opts).then((resp) => {
        /* نخزّن ملفات الموقع فقط — روابط الصوت تنتهي سريعاً فلا تُخزَّن */
        if (same) {
          const copy = resp.clone();
          caches.open(CACHE).then((c) => c.put(e.request, copy)).catch(() => {});
        }
        return resp;
      }).catch((err) => {
        /* عند فشل الشبكة: صفحة التطبيق للتنقل فقط، وخطأ حقيقي لبقية الطلبات */
        if (same) return caches.match("./index.html");
        return Promise.reject(err);
      });
    })
  );
});
