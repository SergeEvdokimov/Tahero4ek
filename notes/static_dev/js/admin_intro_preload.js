/**
 * Warm HTTP cache for admin entrance video while the user is on 2FA.
 * Same URL as admin intro — browser cache makes playback start faster.
 */
(function () {
  var mq = window.matchMedia(
    "(orientation: landscape) and (min-width: 768px)",
  );
  if (!mq.matches) return;

  var url = document.currentScript && document.currentScript.dataset
    ? document.currentScript.dataset.introUrl
    : "";
  if (!url) return;

  function warm() {
    try {
      var link = document.createElement("link");
      link.rel = "preload";
      link.as = "video";
      link.href = url;
      link.type = "video/mp4";
      document.head.appendChild(link);
    } catch (err) {
      /* ignore */
    }

    try {
      fetch(url, {
        method: "GET",
        credentials: "same-origin",
        mode: "same-origin",
      }).catch(function () {});
    } catch (err) {
      /* ignore */
    }

    try {
      var probe = document.createElement("video");
      probe.muted = true;
      probe.preload = "auto";
      probe.setAttribute("playsinline", "");
      probe.src = url;
      probe.load();
    } catch (err) {
      /* ignore */
    }
  }

  if ("requestIdleCallback" in window) {
    window.requestIdleCallback(warm, { timeout: 1500 });
  } else {
    window.setTimeout(warm, 200);
  }
})();
