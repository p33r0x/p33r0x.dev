// p33r0x.dev landing: set the page language from the browser (the
// .lang.ru/.lang.en spans are toggled by the html[data-lang] CSS rules);
// on the first visit also follow it into the docs — afterwards (e.g. via
// the back button) the buttons stay and nothing redirects.
//
// SPDX-License-Identifier: GPL-3.0-or-later
(function () {
  "use strict";

  var lang = (navigator.language || "en").toLowerCase();
  lang = lang.indexOf("ru") === 0 ? "ru" : "en";
  document.documentElement.setAttribute("data-lang", lang);
  document.documentElement.setAttribute("lang", lang);

  var seen = false;
  try {
    seen = sessionStorage.getItem("p33r0x-landing-seen") === "1";
  } catch (e) { /* storage disabled */ }
  if (seen) {
    return;
  }
  try {
    sessionStorage.setItem("p33r0x-landing-seen", "1");
  } catch (e) { /* storage disabled */ }
  location.replace(lang + "/index.html");
})();