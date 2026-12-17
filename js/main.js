// p33r0x.io — language switch (RU/EN) and small UI bits.
// No dependencies; the content lives in index.html as .lang.ru/.lang.en
// blocks toggled by the html[data-lang] attribute (see css/style.css).
//
// SPDX-License-Identifier: GPL-3.0-or-later
(function () {
  "use strict";

  var root = document.documentElement;

  var TITLES = {
    ru: "p33r0x - P2P-мессенджер со сквозным шифрованием по ГОСТ",
    en: "p33r0x - P2P messenger with GOST end-to-end encryption"
  };

  function storedLang() {
    try {
      return localStorage.getItem("p33r0x-lang");
    } catch (e) {
      return null; // storage disabled (private mode etc.)
    }
  }

  function detectLang() {
    var nav = (navigator.language || "en").toLowerCase();
    return nav.indexOf("ru") === 0 ? "ru" : "en";
  }

  function setLang(lang) {
    if (lang !== "ru" && lang !== "en") {
      lang = "en";
    }
    root.setAttribute("data-lang", lang);
    root.setAttribute("lang", lang);
    document.title = TITLES[lang];
    var buttons = document.querySelectorAll("[data-set-lang]");
    for (var i = 0; i < buttons.length; i++) {
      var b = buttons[i];
      if (b.getAttribute("data-set-lang") === lang) {
        b.classList.add("active");
      } else {
        b.classList.remove("active");
      }
    }
    try {
      localStorage.setItem("p33r0x-lang", lang);
    } catch (e) {
      /* storage disabled — ignore */
    }
  }

  // Initial language: the stored choice, else the browser language.
  setLang(storedLang() || detectLang());

  var buttons = document.querySelectorAll("[data-set-lang]");
  for (var i = 0; i < buttons.length; i++) {
    buttons[i].addEventListener("click", function () {
      setLang(this.getAttribute("data-set-lang"));
    });
  }
})();